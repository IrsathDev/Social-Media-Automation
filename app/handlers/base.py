from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(slots=True)
class PlatformPostContext:
    platform: str
    caption: str
    hashtags: str
    media_path: str | None = None
    media_url: str | None = None
    post_type: str = "text"
    title: str | None = None
    post_id: str | None = None


class PlatformHandler(Protocol):
    platform_name: str

    def post(self, context: PlatformPostContext) -> dict[str, Any]:
        ...
