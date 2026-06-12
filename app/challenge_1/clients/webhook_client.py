import requests

from app.config import get_settings
from app.common.logger import get_logger


logger = get_logger(__name__)


class WebhookClient:
    def __init__(self, webhook_url: str | None = None) -> None:
        self.settings = get_settings()
        self.webhook_url = webhook_url or self.settings.WEBHOOK_URL

    def send(self, payload: dict) -> int:
        if not self.webhook_url:
            logger.info("WEBHOOK_URL not configured; skipping webhook notification.")
            return 0

        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=self.settings.WEBHOOK_TIMEOUT,
            )
            response.raise_for_status()
            return response.status_code
        except requests.RequestException as exc:
            logger.warning("Webhook delivery failed: %s", exc)
            return 0
