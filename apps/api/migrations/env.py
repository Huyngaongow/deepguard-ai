from alembic import context

from deepguard.db import Settings, database

engine = database(Settings())
if engine is None:
    raise RuntimeError("Set DATABASE_URL before running migrations")
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
