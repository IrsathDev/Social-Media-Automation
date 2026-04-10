from __future__ import annotations

import logging
from typing import Any

import requests

from app.core.config import get_settings
from app.handlers.base import PlatformHandler, PlatformPostContext

logger = logging.getLogger(__name__)


class LinkedInHandler:
    platform_name = "linkedin"

    def post(self, context: PlatformPostContext) -> dict[str, Any]:
        settings = get_settings()
        if not settings.linkedin_access_token or not settings.linkedin_author_urn:
            return self._error("LinkedIn is not configured")

        text = self._build_text(context)
        headers = {
            "Authorization": f"Bearer {settings.linkedin_access_token}",
            "X-Restli-Protocol-Version": "2.0.0",
            "Content-Type": "application/json",
        }

        payload = {
            "author": settings.linkedin_author_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": text},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }

        if context.media_url:
            payload["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "IMAGE"
            payload["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [
                {"status": "READY", "description": {"text": context.caption[:200]}, "media": context.media_url}
            ]

        try:
            response = requests.post(
                "https://api.linkedin.com/v2/ugcPosts",
                json=payload,
                headers=headers,
                timeout=30,
            )
            if response.status_code not in (200, 201):
                return self._error(f"LinkedIn API error: {response.status_code} {response.text[:500]}")
            post_urn = response.headers.get("x-restli-id") or response.text or ""
            return {
                "platform": self.platform_name,
                "success": True,
                "url": post_urn,
                "error": None,
                "raw_response": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text,
            }
        except Exception as exc:
            logger.exception("LinkedIn post failed")
            return self._error(str(exc))

    def _build_text(self, context: PlatformPostContext) -> str:
        parts = [context.caption.strip()]
        if context.hashtags.strip():
            parts.append(context.hashtags.strip())
        return "\n\n".join(part for part in parts if part)

    def _error(self, message: str) -> dict[str, Any]:
        return {"platform": self.platform_name, "success": False, "url": None, "error": message, "raw_response": None}
