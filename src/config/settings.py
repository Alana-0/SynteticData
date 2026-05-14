from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from sqlalchemy.engine import URL


@dataclass(frozen=True)
class Settings:
    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_db: str = "esus"
    postgres_user: str = "postgres"
    postgres_password: str = ""
    source_schema: str = "public"
    synthetic_schema: str = "synthetic_hospital"
    public_health_schema: str = "public_health"
    random_seed: int = 42
    default_rows_per_table: int = 1000
    log_level: str = "INFO"

    @classmethod
    def from_env_file(cls, env_file: str | Path = ".env") -> "Settings":
        env_path = Path(env_file)
        if env_path.exists():
            load_dotenv(env_path)
        return cls(
            postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
            postgres_port=int(os.getenv("POSTGRES_PORT", "5433")),
            postgres_db=os.getenv("POSTGRES_DB", "esus"),
            postgres_user=os.getenv("POSTGRES_USER", "postgres"),
            postgres_password=os.getenv("POSTGRES_PASSWORD", ""),
            source_schema=os.getenv("SOURCE_SCHEMA", "public"),
            synthetic_schema=os.getenv("SYNTHETIC_SCHEMA", "synthetic_hospital"),
            public_health_schema=os.getenv("PUBLIC_HEALTH_SCHEMA", "public_health"),
            random_seed=int(os.getenv("RANDOM_SEED", "42")),
            default_rows_per_table=int(os.getenv("DEFAULT_ROWS_PER_TABLE", "1000")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )

    def with_overrides(
        self,
        source_schema: Optional[str] = None,
        synthetic_schema: Optional[str] = None,
        default_rows_per_table: Optional[int] = None,
        random_seed: Optional[int] = None,
    ) -> "Settings":
        return replace(
            self,
            source_schema=source_schema or self.source_schema,
            synthetic_schema=synthetic_schema or self.synthetic_schema,
            default_rows_per_table=default_rows_per_table or self.default_rows_per_table,
            random_seed=random_seed or self.random_seed,
        )

    @property
    def sqlalchemy_url(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.postgres_user,
            password=self.postgres_password or None,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
