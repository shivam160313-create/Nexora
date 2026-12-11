"""Factory for instantiating cloud infrastructure providers based on configuration."""

from __future__ import annotations

from functools import lru_cache
import logging
import os
from typing import Optional

from ...config import get_settings
from .aws_provider import AWSCloudProvider
from .base import CloudProvider
from .mock_provider import MockCloudProvider

logger = logging.getLogger("nexora.cloud.factory")


@lru_cache()
def get_cloud_provider(provider_type: Optional[str] = None) -> CloudProvider:
    """Return configured CloudProvider instance, falling back securely to MockCloudProvider.

    Args:
        provider_type: Optional explicit provider identifier ('aws' or 'mock').
                       If omitted, the CLOUD_PROVIDER setting is inspected.
    """
    settings = get_settings()
    selected = (provider_type or settings.CLOUD_PROVIDER or os.getenv("CLOUD_PROVIDER", "mock")).lower()

    if selected == "aws":
        access_key = settings.AWS_ACCESS_KEY_ID or os.getenv("AWS_ACCESS_KEY_ID", "")
        secret_key = settings.AWS_SECRET_ACCESS_KEY or os.getenv("AWS_SECRET_ACCESS_KEY", "")
        region = settings.AWS_DEFAULT_REGION or os.getenv("AWS_DEFAULT_REGION", "us-east-1")

        if access_key and secret_key:
            try:
                logger.info("Initializing AWSCloudProvider with configured credentials (region: %s)", region)
                return AWSCloudProvider(
                    aws_access_key_id=access_key,
                    aws_secret_access_key=secret_key,
                    region_name=region,
                )
            except Exception as exc:
                logger.warning(
                    "Failed to initialize AWSCloudProvider (%s). Falling back to MockCloudProvider.",
                    type(exc).__name__,
                )
        else:
            logger.info("AWS credentials not provided. Falling back to MockCloudProvider.")

    logger.info("Providing MockCloudProvider for local cloud infrastructure simulation.")
    return MockCloudProvider()
