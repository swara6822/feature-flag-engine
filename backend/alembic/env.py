import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------------------------------------------------------------------------
# App imports — must come AFTER sys.path is patched.
#
# All five model imports are intentionally kept even though the names are not
# used directly.  Importing them registers each model with SQLAlchemy's mapper
# so that Base.metadata knows about every table.  Without these imports,
# --autogenerate would produce an empty migration.
# ---------------------------------------------------------------------------
from app.core.config import settings  # noqa: E402
from app.infrastructure.database.base import Base  # noqa: E402
from app.infrastructure.models import (  # noqa: E402 F401
    AuditLogModel,
    FeatureFlagModel,
    RemoteConfigModel,
    SegmentModel,
    SegmentUserModel,
)

# ---------------------------------------------------------------------------
# Alembic config object — provides access to values in alembic.ini
# ---------------------------------------------------------------------------
config = context.config

# Override the placeholder sqlalchemy.url in alembic.ini with our
# pydantic-settings value so we never have credentials in a config file.
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# This is what Alembic inspects when generating --autogenerate migrations.
target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Migration runners
# ---------------------------------------------------------------------------

def run_migrations_offline() -> None:
    """
    Offline mode: generate a SQL script without a live DB connection.
    Useful for reviewing what will run before touching the database.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # render_as_batch is required for SQLite — it lacks ALTER TABLE support
        # so Alembic rewrites the whole table in a temp copy instead.
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Online mode: run migrations directly against a live DB connection.
    Re-uses the engine from session.py to honour check_same_thread=False.
    """
    from app.infrastructure.database.session import engine

    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,  # same reason as above
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()