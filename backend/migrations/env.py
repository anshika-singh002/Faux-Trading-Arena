"""
Alembic environment.

Two ways in:
  * the app (app/core/migrations.py) passes an open connection in config.attributes;
  * the `alembic` command line has none, so an async engine is created from settings.
"""
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.database import Base
from app.core.money import FixedPoint
import app.models  # noqa: F401  (registers every table on Base.metadata)

config = context.config
target_metadata = Base.metadata


def _render_item(type_, obj, autogen_context):
    """Write the app's fixed-point types into migrations as their storage type."""
    if type_ == "type" and isinstance(obj, FixedPoint):
        return "sa.BigInteger()"
    return False


def _run(connection) -> None:
    context.configure(
        render_item=_render_item,
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=connection.dialect.name == "sqlite",   # SQLite cannot ALTER columns in place
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def _run_from_cli() -> None:
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.begin() as connection:
        await connection.run_sync(_run)
    await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline (--sql) mode is not supported: the money migration converts data.")

existing = config.attributes.get("connection")
if existing is not None:
    _run(existing)
else:
    if config.config_file_name:
        fileConfig(config.config_file_name, disable_existing_loggers=False)
    asyncio.run(_run_from_cli())
