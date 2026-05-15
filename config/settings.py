import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class AppSettings:
    database_url: str
    sqlalchemy_track_modifications: bool = False

    @classmethod
    def from_env(cls) -> "AppSettings":
        return cls(
            database_url=os.getenv("DATABASE_URL", "sqlite:///:memory:"),
        )


def load_settings() -> AppSettings:
    return AppSettings.from_env()
