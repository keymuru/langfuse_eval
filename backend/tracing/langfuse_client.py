"""
Singleton Langfuse client for the entire Django application.
"""

import logging
from django.conf import settings

logger = logging.getLogger(__name__)

_langfuse_client = None


def get_langfuse():
    """Return a singleton Langfuse client instance."""
    global _langfuse_client
    if _langfuse_client is None:
        try:
            from langfuse import Langfuse

            _langfuse_client = Langfuse(
                secret_key=settings.LANGFUSE_SECRET_KEY,
                public_key=settings.LANGFUSE_PUBLIC_KEY,
                host=settings.LANGFUSE_HOST,
            )
            logger.info("Langfuse client initialized (host=%s)", settings.LANGFUSE_HOST)
        except Exception as e:
            logger.warning("Failed to initialize Langfuse client: %s", e)
            _langfuse_client = None
    return _langfuse_client


def flush_langfuse():
    """Flush any buffered events to Langfuse."""
    client = get_langfuse()
    if client:
        try:
            client.flush()
        except Exception as e:
            logger.warning("Failed to flush Langfuse: %s", e)
