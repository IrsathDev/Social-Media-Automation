from __future__ import annotations

from app.handlers.base import PlatformHandler, PlatformPostContext
from app.handlers.facebook import FacebookHandler
from app.handlers.instagram import InstagramHandler
from app.handlers.linkedin import LinkedInHandler
from app.handlers.twitter_x import TwitterXHandler


class PlatformHandlerFactory:
    def __init__(self) -> None:
        self._handlers = {
            "linkedin": LinkedInHandler(),
            "facebook": FacebookHandler(),
            "instagram": InstagramHandler(),
            "twitter": TwitterXHandler(),
            "x": TwitterXHandler(),
        }

    def get(self, platform: str) -> PlatformHandler:
        key = platform.strip().lower()
        if key not in self._handlers:
            raise ValueError(f"Unsupported platform: {platform}")
        return self._handlers[key]

    def supported_platforms(self) -> list[str]:
        return ["linkedin", "facebook", "instagram", "twitter"]

    def post(self, platform: str, context: PlatformPostContext) -> dict:
        return self.get(platform).post(context)
