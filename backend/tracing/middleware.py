"""
Django middleware for attaching Langfuse trace context to requests.
"""

import time
import logging
import uuid

logger = logging.getLogger(__name__)


class LangfuseTracingMiddleware:
    """Attaches a trace_id to each API request for Langfuse correlation."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.trace_id = str(uuid.uuid4())
        request.start_time = time.time()

        response = self.get_response(request)

        duration_ms = (time.time() - request.start_time) * 1000
        if request.path.startswith("/api/"):
            logger.debug(
                "Request %s %s completed in %.1fms (trace_id=%s)",
                request.method,
                request.path,
                duration_ms,
                request.trace_id,
            )

        return response
