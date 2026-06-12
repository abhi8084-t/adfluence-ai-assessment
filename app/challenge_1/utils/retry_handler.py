"""
challenge_1/utils/retry_handler.py
Retry configuration for LangChain and httpx calls.
"""
from langchain_core.runnables import Runnable
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import httpx
from app.common.logger import get_logger

logger = get_logger(__name__)


def with_llm_retry(chain: Runnable, max_retries: int = 3) -> Runnable:
    """
    Wrap a LangChain Runnable with built-in retry logic.
    Retries on RateLimitError and transient API errors.
    """
    return chain.with_retry(
        stop_after_attempt=max_retries,
        wait_exponential_jitter=True,
    )


@retry(
    retry=retry_if_exception_type((httpx.ConnectError, httpx.TimeoutException, httpx.HTTPStatusError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    reraise=True,
)
def post_with_retry(client: httpx.Client, url: str, payload: dict) -> httpx.Response:
    """HTTP POST with exponential backoff retry for webhook calls."""
    logger.debug("Posting to webhook: %s", url)
    response = client.post(url, json=payload, timeout=10.0)
    response.raise_for_status()
    return response