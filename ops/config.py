"""
Centralised configuration — 12-factor style, all via environment variables with
safe defaults. No secrets are hard-coded; a `.env` file (see .env.example) is read
if present. Import `settings` everywhere instead of calling os.getenv directly.
"""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from pathlib import Path

# Load a local .env if python-dotenv is available (optional dependency).
try:  # pragma: no cover
    from dotenv import load_dotenv
    load_dotenv()
except Exception:  # pragma: no cover
    pass

ROOT = Path(__file__).resolve().parent.parent


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # Warehouse target: "duckdb" (default, zero-setup) or "postgres" (production).
    warehouse: str = os.getenv("WAREHOUSE", "duckdb")
    duckdb_path: str = os.getenv("GOV_DUCKDB", str(ROOT / "data" / "governance.duckdb"))

    # Postgres connection (only used when warehouse=postgres). Secrets via env only.
    pg_host: str = os.getenv("PGHOST", "localhost")
    pg_port: int = int(os.getenv("PGPORT", "5432"))
    pg_db: str = os.getenv("PGDATABASE", "metricops")
    pg_user: str = os.getenv("PGUSER", "metricops")
    pg_password: str = os.getenv("PGPASSWORD", "")  # never defaulted to a real value

    # Reporting period defaults (overridable per run / per request).
    period_start: str = os.getenv("PERIOD_START", "2026-06-01")
    period_end: str = os.getenv("PERIOD_END", "2026-07-01")

    # Paths
    synth_dir: str = os.getenv("SYNTH_DIR", str(ROOT / "data" / "synthetic"))
    out_dir: str = os.getenv("OUT_DIR", str(ROOT / "data" / "out"))
    seeds_dir: str = str(ROOT / "dbt" / "metric_governance" / "seeds")

    # Ops
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_json: bool = _bool("LOG_JSON", True)
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))

    def pg_dsn(self) -> str:
        return (f"postgresql://{self.pg_user}:{self.pg_password}"
                f"@{self.pg_host}:{self.pg_port}/{self.pg_db}")


settings = Settings()
