from alembic import context

from app.db import engine, schema

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=schema)
    with context.begin_transaction():
        context.run_migrations()
