"""Alembic environment for ProofGrid."""

from __future__ import annotations

from logging.config import fileConfig
from pathlib import Path
import os
import sys

from sqlalchemy import engine_from_config, pool

from alembic import context

# ensure the project root is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proofgrid.db.models import Base  # noqa: E402
from proofgrid.core.config import config  # noqa: E402

config_obj = context.config
if config_obj.config_file_name is not None:
    fileConfig(config_obj.config_file_name)

# prefer the runtime DATABASE_URL, fall back to .env-style default
config_obj.set_main_option("sqlalchemy.url", os.environ.get("DATABASE_URL", config.database_url))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config_obj.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config_obj.get_section(config_obj.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
