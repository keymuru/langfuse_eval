"""
Re-run existing traces with new configurations.
Fetches original inputs from Langfuse and re-executes through the agent pipeline.
"""

import logging
from .models import EvalDataset, EvalDatasetItem, EvalRun
from .engine import execute_eval_run
from tracing.langfuse_client import get_langfuse

logger = logging.getLogger(__name__)


def rerun_traces(
    trace_ids: list[str],
    agent_id: str,
    provider: str,
    model: str,
    temperature: float = 0.7,
    prompt_version: str = "",
    run_name: str = "re-run",
) -> EvalRun:
    """
    Re-run a list of Langfuse traces with a new model/prompt configuration.

    1. Fetch original inputs from Langfuse traces
    2. Create a temporary eval dataset from those inputs
    3. Execute an eval run with the new configuration
    """
    langfuse = get_langfuse()
    if not langfuse:
        raise ValueError("Langfuse client not configured")

    # Create a dataset from the trace inputs
    dataset = EvalDataset.objects.create(
        name=f"Rerun: {run_name}",
        description=f"Auto-created dataset from {len(trace_ids)} re-run traces",
    )

    for trace_id in trace_ids:
        try:
            trace = langfuse.fetch_trace(trace_id)
            trace_data = trace.data if hasattr(trace, "data") else trace

            input_text = ""
            expected_output = ""

            if hasattr(trace_data, "input"):
                input_text = str(trace_data.input) if trace_data.input else ""
            if hasattr(trace_data, "output"):
                expected_output = str(trace_data.output) if trace_data.output else ""

            if input_text:
                EvalDatasetItem.objects.create(
                    dataset=dataset,
                    input=input_text,
                    expected_output=expected_output,
                    source_trace_id=trace_id,
                    metadata={
                        "original_trace_id": trace_id,
                        "rerun": True,
                    },
                )
        except Exception as e:
            logger.warning("Failed to fetch trace %s: %s", trace_id, e)

    if dataset.items.count() == 0:
        dataset.delete()
        raise ValueError("No valid traces found to re-run")

    # Create and execute eval run
    run = EvalRun.objects.create(
        name=run_name,
        dataset=dataset,
        agent_id=agent_id,
        provider=provider,
        model=model,
        temperature=temperature,
        prompt_version=prompt_version,
        metadata={"type": "rerun", "original_trace_ids": trace_ids},
    )

    execute_eval_run(run)
    return run
