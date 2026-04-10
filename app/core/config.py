from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Social Media Automation"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    log_level: str = "INFO"
    timezone: str = "Asia/Riyadh"

    database_url: str = "sqlite:///./data/social_posts.db"
    scheduler_interval_seconds: int = 60
    scheduler_batch_size: int = 25
    max_retries: int = 3
    retry_base_seconds: int = 30

    data_dir: str = "./data"
    log_dir: str = "./logs"
    content_dir: str = "./content"
    images_dir: str = "./content/images"
    videos_dir: str = "./content/videos"

    admin_username: str = "admin"
    admin_password: str = "change-me"
    secret_key: str = "change-me"

    linkedin_access_token: str = "77w6pd33nhgmow"
    linkedin_author_urn: str = "WPL_AP1.GVDVIvU8PB8U8bwk.3X6rVw=="

    facebook_access_token: str = "EAAVblODp7PkBQT8QDyEIZASiiWU9bKTV2sdeuvZBFHONWcKotZCN09ZChWDcJvB33QtqZAvzQk15YZALGE6RZCleVNGkURMOvYd2ln8iNlY7opPwuW7s53ZBFe93ZB9gqgcZA28gPldUf58kuicXQGtFzS6tVf6Pwq4BQobtI84QOHrMCMjhH2wSnq6I9szrVnq5wo0yTff22jGSUNoOH4YBZCdxEcdzsktAng3QO5JCVrb0C5jWXzXw1H3KdAZD"
    facebook_page_id: str = "61578564969397"

    instagram_access_token: str = ""
    instagram_account_id: str = ""

    make_webhook_url: str = ""
    twitter_bearer_token: str = ""

    cloudinary_cloud_name: str = "Root_KSA"
    cloudinary_api_key: str = "773397974525553"
    cloudinary_api_secret: str = "9VbE9oorb35pNac9QJV60TXkPQE"

    @field_validator("data_dir", "log_dir", "content_dir", "images_dir", "videos_dir")
    @classmethod
    def _normalize_path(cls, value: str) -> str:
        return str(Path(value))

    @property
    def sqlite_path(self) -> str | None:
        if self.database_url.startswith("sqlite:///"):
            return self.database_url.replace("sqlite:///", "", 1)
        return None

    def model_dump_safe(self) -> dict[str, Any]:
        data = self.model_dump()
        for key in (
            "admin_password",
            "secret_key",
            "linkedin_access_token",
            "facebook_access_token",
            "instagram_access_token",
            "make_webhook_url",
            "twitter_bearer_token",
            "cloudinary_api_key",
            "cloudinary_api_secret",
        ):
            if data.get(key):
                data[key] = "***"
        return data


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
