"""
Decorators for tracing functions with Langfuse.
"""

import functools
import time
import logging
from tracing.langfuse_client import get_langfuse

logger = logging.getLogger(__name__)


def traced(name=None, span_type="default"):
    """
    Decorator to trace a function call in Langfuse.
    Creates a span under the current trace.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            trace_name = name or func.__name__
            langfuse = get_langfuse()
            start = time.time()

            # Try to get parent observation from kwargs
            parent_obs = kwargs.pop("_parent_observation", None)

            span = None
            if langfuse and parent_obs:
                span = parent_obs.start_observation(name=trace_name, as_type="span", metadata={"type": span_type})
            elif langfuse:
                span = langfuse.start_observation(name=trace_name, as_type="span", metadata={"type": span_type})

            try:
                result = func(*args, **kwargs)
                duration_ms = (time.time() - start) * 1000

                if span:
                    span.update(
                        output=str(result)[:1000] if result else None,
                        metadata={"duration_ms": round(duration_ms, 1)},
                    )
                    span.end()

                return result
            except Exception as e:
                if span:
                    span.update(
                        level="ERROR",
                        status_message=str(e),
                    )
                    span.end()
                raise

        return wrapper

    return decorator
