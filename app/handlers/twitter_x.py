from __future__ import annotations

import logging
from typing import Any

import requests

from app.core.config import get_settings
from app.handlers.base import PlatformPostContext

logger = logging.getLogger(__name__)


class TwitterXHandler:
    platform_name = "twitter"

    def post(self, context: PlatformPostContext) -> dict[str, Any]:
        settings = get_settings()
        if not settings.make_webhook_url:
            return self._error("Twitter/X is configured to use Make.com webhook, but MAKE_WEBHOOK_URL is missing")

        payload = {
            "platform": self.platform_name,
            "post_id": context.post_id,
            "post_type": context.post_type,
            "caption": context.caption,
            "hashtags": context.hashtags,
            "media_path": context.media_path,
            "media_url": context.media_url,
        }

        try:
            response = requests.post(settings.make_webhook_url, json=payload, timeout=30)
            if response.status_code not in (200, 201, 202, 204):
                return self._error(f"Make.com webhook error: {response.status_code} {response.text[:500]}")

            response_body: Any
            try:
                response_body = response.json()
            except Exception:
                response_body = response.text

            return {
                "platform": self.platform_name,
                "success": True,
                "url": getattr(response, "url", settings.make_webhook_url),
                "error": None,
                "raw_response": response_body,
            }
        except Exception as exc:
            logger.exception("Twitter/X webhook post failed")
            return self._error(str(exc))

    def _error(self, message: str) -> dict[str, Any]:
        return {"platform": self.platform_name, "success": False, "url": None, "error": message, "raw_response": None}
