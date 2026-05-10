"""
Evaluation run engine — executes agents on datasets and records results.
"""

import time
import logging
from django.utils import timezone

from .models import EvalRun, EvalRunItem, EvalDatasetItem
from .evaluators import run_evaluators
from chat.llm_providers import get_provider, ModelConfig
from agents.registry import get_agent
from tracing.langfuse_client import get_langfuse, flush_langfuse

logger = logging.getLogger(__name__)


def execute_eval_run(run: EvalRun, evaluator_names: list[str] | None = None):
    """
    Execute an evaluation run: iterate over dataset items, invoke the agent,
    score outputs, and record results. Creates a Langfuse experiment.
    """
    langfuse = get_langfuse()

    # Update run status
    run.status = "running"
    dataset_items = list(run.dataset.items.all())
    run.total_items = len(dataset_items)
    run.save()

    # Create Langfuse dataset/experiment if possible
    langfuse_dataset = None
    if langfuse and run.dataset.langfuse_dataset_id:
        try:
            langfuse_dataset = langfuse.get_dataset(run.dataset.langfuse_dataset_id)
        except Exception as e:
            logger.warning("Could not fetch Langfuse dataset: %s", e)

    # Get agent config
    agent = get_agent(run.agent_id) or {}
    system_prompt = agent.get("system_prompt", "You are a helpful AI assistant.")

    config = ModelConfig(
        provider=run.provider,
        model=run.model,
        temperature=run.temperature,
        system_prompt=system_prompt,
    )

    total_latency = 0
    total_score_sum = 0
    score_count = 0

    for idx, item in enumerate(dataset_items):
        try:
            result = _execute_single_item(
                item=item,
                run=run,
                config=config,
                system_prompt=system_prompt,
                evaluator_names=evaluator_names,
                langfuse=langfuse,
            )

            run.completed_items = idx + 1
            if result.scores:
                avg_item_score = sum(result.scores.values()) / len(result.scores)
                total_score_sum += avg_item_score
                score_count += 1
            total_latency += result.latency_ms
            run.save(update_fields=["completed_items"])

        except Exception as e:
            logger.exception("Failed to evaluate item %s", item.id)
            EvalRunItem.objects.create(
                run=run,
                dataset_item=item,
                input=item.input,
                expected_output=item.expected_output,
                error=str(e),
            )
            run.completed_items = idx + 1
            run.save(update_fields=["completed_items"])

    # Finalize run
    run.status = "completed"
    run.completed_at = timezone.now()
    run.avg_latency_ms = total_latency / len(dataset_items) if dataset_items else 0
    run.avg_score = total_score_sum / score_count if score_count > 0 else None
    run.save()

    flush_langfuse()
    logger.info("Eval run %s completed: %d items, avg_score=%.3f", run.name, len(dataset_items), run.avg_score or 0)
    return run


def _execute_single_item(
    item: EvalDatasetItem,
    run: EvalRun,
    config: ModelConfig,
    system_prompt: str,
    evaluator_names: list[str] | None,
    langfuse,
) -> EvalRunItem:
    """Execute a single eval item — call the LLM and score the output."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": item.input},
    ]

    # Create Langfuse trace for this eval item
    trace = None
    generation = None
    if langfuse:
        try:
            trace = langfuse.trace(
                name=f"eval-{run.agent_id}",
                input=item.input,
                metadata={
                    "eval_run_id": str(run.id),
                    "eval_run_name": run.name,
                    "dataset_id": str(run.dataset_id),
                    "dataset_item_id": str(item.id),
                    "agent_id": run.agent_id,
                    "provider": run.provider,
                    "model": run.model,
                    "prompt_version": run.prompt_version,
                    "code_version": run.code_version,
                },
                tags=["eval", run.agent_id, run.model],
            )
            generation = trace.generation(
                name="eval-llm-call",
                model=run.model,
                input=messages,
                metadata={"temperature": config.temperature},
            )
        except Exception:
            pass

    # Call LLM
    start = time.time()
    provider = get_provider(config.provider)
    response = provider.complete(messages, config)
    latency_ms = (time.time() - start) * 1000

    # End generation in Langfuse
    if generation:
        try:
            generation.end(
                output=response.content,
                usage={
                    "input": response.tokens_input,
                    "output": response.tokens_output,
                },
            )
        except Exception:
            pass

    # Run evaluators
    scores = run_evaluators(
        input_text=item.input,
        expected=item.expected_output,
        actual=response.content,
        evaluator_names=evaluator_names,
    )

    # Publish scores to Langfuse
    if trace:
        for score_name, score_value in scores.items():
            try:
                langfuse.score(
                    trace_id=trace.id,
                    name=score_name,
                    value=score_value,
                    comment=f"Eval run: {run.name}",
                )
            except Exception:
                pass

    if trace:
        try:
            trace.update(output=response.content[:500])
        except Exception:
            pass

    # Save result
    run_item = EvalRunItem.objects.create(
        run=run,
        dataset_item=item,
        input=item.input,
        expected_output=item.expected_output,
        actual_output=response.content,
        trace_id=trace.id if trace else "",
        scores=scores,
        latency_ms=latency_ms,
        cost=response.cost,
        tokens_used=response.tokens_input + response.tokens_output,
    )

    return run_item
