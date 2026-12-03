"""
AGEI Python SDK

Official Python client library for AI Governance Evidence Infrastructure (AGEI).

Example:
    from agei_sdk import AGEIClient

    client = AGEIClient(
        base_url="https://your-agei-instance.com",
        api_key="your_api_key"
    )

    result = client.evaluate_gate(...)
"""

from .client import AGEIClient, AGEIClientError
from .version import __version__

__all__ = ["AGEIClient", "AGEIClientError", "__version__"]
