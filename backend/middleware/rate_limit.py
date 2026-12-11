"""Rate limiting configuration using slowapi."""

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

from ..config import get_settings

settings = get_settings()

# Initialize global limiter instance with default limits from settings
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[settings.RATE_LIMIT],
    headers_enabled=True,
)

__all__ = ["limiter", "_rate_limit_exceeded_handler"]
