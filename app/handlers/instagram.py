from __future__ import annotations

import logging
from typing import Any

import requests

from app.core.config import get_settings
from app.handlers.base import PlatformPostContext
from app.image_hosting import ImageHosting

logger = logging.getLogger(__name__)


class InstagramHandler:
    platform_name = "instagram"

    def __init__(self) -> None:
        self.hosting = ImageHosting()

    def post(self, context: PlatformPostContext) -> dict[str, Any]:
        settings = get_settings()
        if not settings.instagram_access_token or not settings.instagram_account_id:
            return self._error("Instagram is not configured")

        if not context.media_path and not context.media_url:
            return self._error("Instagram requires an image or video media asset")

        try:
            media_url = context.media_url
            if not media_url and context.media_path:
                media_url = self._upload_if_needed(context.media_path)

            if not media_url:
                return self._error("Could not resolve a hosted media URL")

            create_payload = {
                "caption": self._build_text(context),
                "access_token": settings.instagram_access_token,
            }

            if context.post_type.lower() == "video":
                create_payload["media_type"] = "VIDEO"
                create_payload["video_url"] = media_url
            else:
                create_payload["image_url"] = media_url

            create_url = f"https://graph.facebook.com/v18.0/{settings.instagram_account_id}/media"
            create_response = requests.post(create_url, data=create_payload, timeout=30)
            if create_response.status_code not in (200, 201):
                return self._error(f"Instagram media container error: {create_response.status_code} {create_response.text[:500]}")

            creation_id = create_response.json().get("id")
            if not creation_id:
                return self._error("Instagram did not return a media creation ID")

            publish_url = f"https://graph.facebook.com/v18.0/{settings.instagram_account_id}/media_publish"
            publish_payload = {
                "creation_id": creation_id,
                "access_token": settings.instagram_access_token,
            }
            publish_response = requests.post(publish_url, data=publish_payload, timeout=30)
            if publish_response.status_code not in (200, 201):
                return self._error(
                    f"Instagram publish error: {publish_response.status_code} {publish_response.text[:500]}"
                )

            body = publish_response.json()
            post_id = body.get("id") or creation_id
            return {
                "platform": self.platform_name,
                "success": True,
                "url": post_id,
                "error": None,
                "raw_response": body,
                "media_url": media_url,
            }
        except Exception as exc:
            logger.exception("Instagram post failed")
            return self._error(str(exc))

    def _upload_if_needed(self, media_path: str) -> str:
        if media_path.lower().endswith((".mp4", ".mov", ".avi", ".mkv")):
            return self.hosting.upload_video(media_path)
        return self.hosting.upload_image(media_path)

    def _build_text(self, context: PlatformPostContext) -> str:
        parts = [context.caption.strip()]
        if context.hashtags.strip():
            parts.append(context.hashtags.strip())
        return "\n\n".join(part for part in parts if part)

    def _error(self, message: str) -> dict[str, Any]:
        return {"platform": self.platform_name, "success": False, "url": None, "error": message, "raw_response": None}
