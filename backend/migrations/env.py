from alembic import context
from sqlalchemy import create_engine, pool, text

from foodwise.config import get_settings
from foodwise.db import models  # noqa: F401  (registers tables)
from foodwise.db.base import Base

target_metadata = Base.metadata


def _url() -> str:
    return context.config.attributes.get("database_url") or get_settings().database_url


def run_migrations_offline() -> None:
    context.configure(url=_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            # Migrations run as the non-superuser app role; bypass FORCE RLS so data migrations see all rows.
            connection.execute(text("SELECT set_config('app.bypass_rls', 'on', true)"))
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
