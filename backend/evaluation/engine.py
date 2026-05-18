"""
Evaluation run engine — executes agents on datasets and records results.
"""

import asyncio
import time
import logging
from django.utils import timezone

from langfuse import observe

from .models import EvalRun, EvalRunItem, EvalDatasetItem
from .evaluators import run_evaluators
from chat.copilot_service import create_chat_session, stream_session_response
from agents.registry import get_agent
from tracing.langfuse_client import get_langfuse, flush_langfuse

logger = logging.getLogger(__name__)


def execute_eval_run(run: EvalRun, evaluator_names: list[str] | None = None):
    """
    Execute an evaluation run: iterate over dataset items, invoke the agent,
    score outputs, and record results. Creates a Langfuse experiment.
    """
    # Run the async evaluation in an event loop
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(
            _async_execute_eval_run(run, evaluator_names)
        )
    finally:
        loop.close()


@observe(name="eval_run")
async def _async_execute_eval_run(run: EvalRun, evaluator_names: list[str] | None = None):
    """Async implementation of eval run execution."""
    langfuse = get_langfuse()

    run.status = "running"
    dataset_items = list(run.dataset.items.all())
    run.total_items = len(dataset_items)
    run.save()

    # Get agent config
    agent = get_agent(run.agent_id) or {}
    system_prompt = agent.get("system_prompt", "You are a helpful AI assistant.")

    total_latency = 0
    total_score_sum = 0
    score_count = 0

    for idx, item in enumerate(dataset_items):
        try:
            result = await _execute_single_item(
                item=item,
                run=run,
                model=run.model,
                system_prompt=system_prompt,
                agent_id=run.agent_id,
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


@observe(name="eval_item", as_type="generation")
async def _execute_single_item(
    item: EvalDatasetItem,
    run: EvalRun,
    model: str,
    system_prompt: str,
    agent_id: str,
    evaluator_names: list[str] | None,
    langfuse,
) -> EvalRunItem:
    """Execute a single eval item — call LLM via Copilot SDK and score the output."""
    # Create Langfuse trace for this eval item
    trace = None
    if langfuse:
        try:
            trace = langfuse.trace(
                name=f"eval-{agent_id}",
                input=item.input,
                metadata={
                    "eval_run_id": str(run.id),
                    "eval_run_name": run.name,
                    "dataset_id": str(run.dataset_id),
                    "dataset_item_id": str(item.id),
                    "agent_id": agent_id,
                    "model": model,
                    "prompt_version": run.prompt_version,
                    "code_version": run.code_version,
                },
                tags=["eval", agent_id, model],
            )
        except Exception:
            pass

    # Call LLM via Copilot SDK
    start = time.time()
    session = await create_chat_session(
        model=model,
        system_prompt=system_prompt,
        agent_id=agent_id,
    )

    full_response = ""
    try:
        async for event in stream_session_response(session, item.input):
            if event["type"] == "text_delta":
                full_response += event.get("content", "")
            elif event["type"] == "done":
                full_response = event.get("full_response", full_response)
                break
            elif event["type"] == "error":
                raise RuntimeError(event["error"])
    finally:
        try:
            session.destroy()
        except Exception:
            pass

    latency_ms = (time.time() - start) * 1000

    # Run evaluators
    scores = run_evaluators(
        input_text=item.input,
        expected=item.expected_output,
        actual=full_response,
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
        try:
            trace.update(output=full_response[:500])
        except Exception:
            pass

    # Save result
    run_item = EvalRunItem.objects.create(
        run=run,
        dataset_item=item,
        input=item.input,
        expected_output=item.expected_output,
        actual_output=full_response,
        trace_id=trace.id if trace else "",
        scores=scores,
        latency_ms=latency_ms,
    )

    return run_item
