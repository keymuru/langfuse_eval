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

            # Try to get trace from kwargs or first arg if it's a request
            trace_id = kwargs.pop("_trace_id", None)
            parent_span = kwargs.pop("_parent_span", None)

            span = None
            if langfuse and parent_span:
                span = parent_span.span(name=trace_name, metadata={"type": span_type})
            elif langfuse and trace_id:
                span = langfuse.span(
                    trace_id=trace_id, name=trace_name, metadata={"type": span_type}
                )

            try:
                result = func(*args, **kwargs)
                duration_ms = (time.time() - start) * 1000

                if span:
                    span.end(
                        output=str(result)[:1000] if result else None,
                        metadata={"duration_ms": round(duration_ms, 1)},
                    )

                return result
            except Exception as e:
                if span:
                    span.end(
                        level="ERROR",
                        status_message=str(e),
                    )
                raise

        return wrapper

    return decorator
