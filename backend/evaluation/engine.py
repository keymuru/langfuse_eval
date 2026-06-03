"""
Evaluation run engine — executes agents on datasets and records results.
Supports running experiments from Langfuse datasets via the SDK.
"""

import asyncio
import concurrent.futures
import time
import logging
from django.utils import timezone

from .models import EvalRun, EvalRunItem, EvalDatasetItem
from .evaluators import run_evaluators
from chat.copilot_service import create_chat_session, stream_session_response
from agents.registry import get_agent
from tracing.langfuse_client import get_langfuse, flush_langfuse

logger = logging.getLogger(__name__)


def execute_eval_run(run: EvalRun, evaluator_names: list[str] | None = None):
    """
    Execute an evaluation run: iterate over dataset items, invoke the agent,
    score outputs, and record results. Links traces to Langfuse dataset items.
    """
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(
            _async_execute_eval_run(run, evaluator_names)
        )
    finally:
        loop.close()


def run_langfuse_experiment(
    dataset_name: str,
    run_name: str,
    agent_id: str = "general_chat",
    model: str = "gpt-4.1",
):
    """
    Run an experiment using a dataset FROM Langfuse.
    Fetches dataset items from Langfuse, runs them through our app,
    and tracks results back in Langfuse.
    """
    langfuse = get_langfuse()
    if not langfuse:
        raise ValueError("Langfuse client not configured")

    # Get agent system prompt
    agent = get_agent(agent_id) or {}
    system_prompt = agent.get("system_prompt", "You are a helpful AI assistant.")

    # Fetch dataset from Langfuse
    logger.info("Fetching dataset '%s' from Langfuse...", dataset_name)
    dataset = langfuse.get_dataset(dataset_name)
    logger.info("Found %d items in dataset", len(dataset.items))

    # Process each item
    for item in dataset.items:
        try:
            # Create a trace for this item
            trace = langfuse.start_observation(
                name=f"experiment-{agent_id}",
                as_type="span",
                input=item.input,
                metadata={
                    "dataset_name": dataset_name,
                    "dataset_item_id": item.id,
                    "agent_id": agent_id,
                    "model": model,
                    "expected_output": item.expected_output,
                },
            )

            # Run through our application logic
            output = _run_item_sync(
                input_text=item.input,
                expected_output=item.expected_output,
                system_prompt=system_prompt,
                agent_id=agent_id,
                model=model,
            )

            # Update and end the trace
            trace.update(output=output)
            trace.end()

            # Link trace to dataset item (creates the experiment run item)
            langfuse.api.dataset_run_items.create(
                run_name=run_name,
                dataset_item_id=item.id,
                trace_id=trace.trace_id,
                metadata={"model": model, "agent_id": agent_id},
            )
            logger.info("Processed item: %s", item.input[:50])

        except Exception as e:
            logger.exception("Failed to process item: %s", item.input[:50])

    flush_langfuse()
    logger.info("Experiment '%s' completed on dataset '%s'", run_name, dataset_name)


def run_sdk_experiment(
    dataset_name: str,
    run_name: str | None = None,
    agent_id: str = "general_chat",
    model: str = "gpt-4.1",
    evaluator_names: list[str] | None = None,
):
    """
    Run an experiment using langfuse.run_experiment() — the high-level SDK runner.

    This is the recommended approach from the Langfuse docs. The SDK handles:
    - Concurrent execution with configurable limits
    - Automatic tracing of all executions
    - Dataset run creation & linking in the Langfuse UI
    - Error isolation per item

    Can be triggered via the API or via the Langfuse UI webhook
    (Datasets → Start Experiment → Custom Experiment → Run).
    """
    langfuse = get_langfuse()
    if not langfuse:
        raise ValueError("Langfuse client not configured")

    agent = get_agent(agent_id) or {}
    system_prompt = agent.get("system_prompt", "You are a helpful AI assistant.")

    logger.info(
        "Starting SDK experiment on dataset '%s' (agent=%s, model=%s)",
        dataset_name, agent_id, model,
    )

    # Fetch dataset items from Langfuse
    dataset = langfuse.get_dataset(dataset_name)
    logger.info("Found %d items in dataset '%s'", len(dataset.items), dataset_name)

    # Task function: runs each item through our actual application logic
    def task(*, item, **kwargs):
        input_text = item.input if hasattr(item, "input") else item.get("input", "")
        return _run_item_sync(
            input_text=input_text,
            expected_output=getattr(item, "expected_output", None)
            or item.get("expected_output"),
            system_prompt=system_prompt,
            agent_id=agent_id,
            model=model,
        )

    # Build item-level evaluators
    sdk_evaluators = _build_sdk_evaluators(evaluator_names)

    # Run the experiment via the SDK
    result = langfuse.run_experiment(
        name=f"experiment-{agent_id}",
        run_name=run_name,
        description=f"Agent: {agent_id} | Model: {model}",
        data=dataset.items,
        task=task,
        evaluators=sdk_evaluators,
        max_concurrency=5,
        metadata={"agent_id": agent_id, "model": model},
    )

    flush_langfuse()

    logger.info(
        "SDK experiment completed: run_name=%s, items=%d, url=%s",
        result.run_name,
        len(result.item_results),
        getattr(result, "dataset_run_url", "N/A"),
    )
    return result


def _build_sdk_evaluators(evaluator_names: list[str] | None = None):
    """
    Build a list of evaluator functions compatible with langfuse.run_experiment().

    Each evaluator receives (*, input, output, expected_output, metadata, **kwargs)
    and returns {"name": ..., "value": ..., "comment": ...}.
    """
    if evaluator_names is None:
        evaluator_names = ["contains", "length"]

    sdk_evaluators = []

    if "exact_match" in evaluator_names:
        def exact_match_eval(*, output, expected_output=None, **kwargs):
            if not expected_output:
                return {"name": "exact_match", "value": 0.0}
            score = 1.0 if output.strip().lower() == expected_output.strip().lower() else 0.0
            return {"name": "exact_match", "value": score}
        sdk_evaluators.append(exact_match_eval)

    if "contains" in evaluator_names:
        def contains_eval(*, output, expected_output=None, **kwargs):
            if not expected_output:
                return {"name": "contains", "value": 0.0}
            keywords = [k.strip() for k in expected_output.split(",") if k.strip()]
            if not keywords:
                return {"name": "contains", "value": 0.0}
            matches = sum(1 for k in keywords if k.lower() in output.lower())
            return {"name": "contains", "value": matches / len(keywords)}
        sdk_evaluators.append(contains_eval)

    if "length" in evaluator_names:
        def length_eval(*, output, **kwargs):
            length = len(output)
            if length < 50:
                score = length / 50
            elif length > 2000:
                score = max(0, 1 - (length - 2000) / 2000)
            else:
                score = 1.0
            return {"name": "length", "value": score}
        sdk_evaluators.append(length_eval)

    return sdk_evaluators


def _run_item_sync(
    input_text: str,
    expected_output: str | None,
    system_prompt: str,
    agent_id: str,
    model: str,
) -> str:
    """
    Synchronous wrapper to run a single item through the Copilot SDK.

    Uses a ThreadPoolExecutor so this is safe to call from inside an already-
    running event loop (e.g. when invoked via langfuse.run_experiment() which
    manages its own async context). Each worker thread gets a clean event loop
    via asyncio.run(), avoiding "Cannot run the event loop while another loop
    is running" errors.
    """
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(
            lambda: asyncio.run(
                _run_item_async(input_text, system_prompt, agent_id, model)
            )
        )
        return future.result()


async def _run_item_async(
    input_text: str,
    system_prompt: str,
    agent_id: str,
    model: str,
) -> str:
    """Run a single dataset item through the Copilot SDK."""
    session = await create_chat_session(
        model=model,
        system_prompt=system_prompt,
        agent_id=agent_id,
    )

    full_response = ""
    try:
        async for event in stream_session_response(session, input_text):
            if event["type"] == "text_delta":
                full_response += event.get("content", "")
            elif event["type"] == "done":
                full_response = event.get("full_response", full_response)
                break
            elif event["type"] == "error":
                raise RuntimeError(event["error"])
    finally:
        try:
            await session.destroy()
        except Exception:
            pass

    return full_response


async def _async_execute_eval_run(run: EvalRun, evaluator_names: list[str] | None = None):
    """Async implementation of eval run execution with Langfuse dataset linking."""
    langfuse = get_langfuse()

    run.status = "running"
    dataset_items = list(run.dataset.items.all())
    run.total_items = len(dataset_items)
    run.save()

    # Get agent config
    agent = get_agent(run.agent_id) or {}
    system_prompt = agent.get("system_prompt", "You are a helpful AI assistant.")

    # Try to get Langfuse dataset for linking
    lf_dataset = None
    lf_dataset_items = {}
    if langfuse and run.dataset.langfuse_dataset_id:
        try:
            lf_dataset = langfuse.get_dataset(run.dataset.name)
            for lf_item in lf_dataset.items:
                lf_dataset_items[lf_item.input] = lf_item
            logger.info("Linked to Langfuse dataset: %s", run.dataset.name)
        except Exception as e:
            logger.warning("Could not link to Langfuse dataset: %s", e)

    total_latency = 0
    total_score_sum = 0
    score_count = 0

    for idx, item in enumerate(dataset_items):
        try:
            lf_item = lf_dataset_items.get(item.input)

            result = await _execute_single_item(
                item=item,
                run=run,
                model=run.model,
                system_prompt=system_prompt,
                agent_id=run.agent_id,
                evaluator_names=evaluator_names,
                langfuse=langfuse,
                lf_dataset_item=lf_item,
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


async def _execute_single_item(
    item: EvalDatasetItem,
    run: EvalRun,
    model: str,
    system_prompt: str,
    agent_id: str,
    evaluator_names: list[str] | None,
    langfuse,
    lf_dataset_item=None,
) -> EvalRunItem:
    """Execute a single eval item — call LLM via Copilot SDK and score the output."""
    trace = None
    if langfuse:
        try:
            trace = langfuse.start_observation(
                name=f"eval-{agent_id}",
                as_type="span",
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
            await session.destroy()
        except Exception:
            pass

    latency_ms = (time.time() - start) * 1000

    # Run local evaluators
    scores = await run_evaluators(
        input_text=item.input,
        expected=item.expected_output,
        actual=full_response,
        evaluator_names=evaluator_names,
    )

    # Publish scores and link to Langfuse dataset item
    if trace:
        for score_name, score_value in scores.items():
            try:
                trace.score(name=score_name, value=score_value, comment=f"Eval run: {run.name}")
            except Exception:
                pass

        try:
            trace.update(output=full_response[:500])
            trace.end()
        except Exception:
            pass

        # Link trace to Langfuse dataset item — this enables Langfuse UI evaluators
        if lf_dataset_item:
            try:
                lf_dataset_item.link(trace_or_observation=trace, run_name=run.name)
                logger.debug("Linked trace to dataset item: %s", item.input[:50])
            except Exception as e:
                logger.warning("Failed to link trace to dataset item: %s", e)

    # Save result
    run_item = EvalRunItem.objects.create(
        run=run,
        dataset_item=item,
        input=item.input,
        expected_output=item.expected_output,
        actual_output=full_response,
        trace_id=trace.trace_id if trace else "",
        scores=scores,
        latency_ms=latency_ms,
    )

    return run_item
