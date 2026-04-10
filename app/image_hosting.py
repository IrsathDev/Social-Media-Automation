"""
Cloudinary-backed media hosting for Instagram and other platforms that require a public URL.
"""

from __future__ import annotations

import logging
from pathlib import Path

import cloudinary
import cloudinary.uploader

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class ImageHosting:
    """Upload images/videos to Cloudinary and return public URLs."""

    def __init__(self) -> None:
        settings = get_settings()
        self.enabled = bool(
            settings.cloudinary_cloud_name and settings.cloudinary_api_key and settings.cloudinary_api_secret
        )
        if self.enabled:
            cloudinary.config(
                cloud_name=settings.cloudinary_cloud_name,
                api_key=settings.cloudinary_api_key,
                api_secret=settings.cloudinary_api_secret,
                secure=True,
            )
        else:
            logger.warning("Cloudinary is not configured. Hosted media uploads are disabled.")

    def upload_image(self, image_path: str, public_id: str | None = None) -> str:
        if not self.enabled:
            raise RuntimeError("Cloudinary is not configured")

        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        result = cloudinary.uploader.upload(
            str(path),
            public_id=public_id,
            folder="social_media_posts",
            resource_type="image",
        )
        url = result.get("secure_url")
        if not url:
            raise RuntimeError("Cloudinary did not return a secure_url")
        logger.info("Image uploaded successfully: %s", url)
        return url

    def upload_video(self, video_path: str, public_id: str | None = None) -> str:
        if not self.enabled:
            raise RuntimeError("Cloudinary is not configured")

        path = Path(video_path)
        if not path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        result = cloudinary.uploader.upload(
            str(path),
            public_id=public_id,
            folder="social_media_posts",
            resource_type="video",
        )
        url = result.get("secure_url")
        if not url:
            raise RuntimeError("Cloudinary did not return a secure_url")
        logger.info("Video uploaded successfully: %s", url)
        return url

    def delete_media(self, public_id: str, resource_type: str = "image") -> None:
        if not self.enabled:
            return
        try:
            cloudinary.uploader.destroy(public_id, resource_type=resource_type)
            logger.info("Deleted %s: %s", resource_type, public_id)
        except Exception:
            logger.exception("Failed to delete media: %s", public_id)
