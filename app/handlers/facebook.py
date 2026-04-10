from __future__ import annotations

import logging
from typing import Any

import requests

from app.core.config import get_settings
from app.handlers.base import PlatformPostContext

logger = logging.getLogger(__name__)


class FacebookHandler:
    platform_name = "facebook"

    def post(self, context: PlatformPostContext) -> dict[str, Any]:
        settings = get_settings()
        if not settings.facebook_access_token or not settings.facebook_page_id:
            return self._error("Facebook is not configured")

        try:
            if context.media_url:
                url = f"https://graph.facebook.com/v18.0/{settings.facebook_page_id}/photos"
                data = {
                    "caption": self._build_text(context),
                    "url": context.media_url,
                    "access_token": settings.facebook_access_token,
                }
            else:
                url = f"https://graph.facebook.com/v18.0/{settings.facebook_page_id}/feed"
                data = {
                    "message": self._build_text(context),
                    "access_token": settings.facebook_access_token,
                }

            response = requests.post(url, data=data, timeout=30)
            if response.status_code not in (200, 201):
                return self._error(f"Facebook API error: {response.status_code} {response.text[:500]}")

            body = response.json()
            post_id = body.get("post_id") or body.get("id") or ""
            return {
                "platform": self.platform_name,
                "success": True,
                "url": post_id,
                "error": None,
                "raw_response": body,
            }
        except Exception as exc:
            logger.exception("Facebook post failed")
            return self._error(str(exc))

    def _build_text(self, context: PlatformPostContext) -> str:
        parts = [context.caption.strip()]
        if context.hashtags.strip():
            parts.append(context.hashtags.strip())
        return "\n\n".join(part for part in parts if part)

    def _error(self, message: str) -> dict[str, Any]:
        return {"platform": self.platform_name, "success": False, "url": None, "error": message, "raw_response": None}
