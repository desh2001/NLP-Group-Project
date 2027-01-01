from alembic import op

from app.db import schema

revision = "0001"
down_revision = None


def upgrade():
    schema.create_all(op.get_bind())


def downgrade():
    schema.drop_all(op.get_bind())
