"""Directory alias

Revision ID: 5c1d7a94e2b6
Revises: 1c33a28970a2
Create Date: 2026-12-08 10:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "5c1d7a94e2b6"
down_revision = "1c33a28970a2"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "directory_alias",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("directory_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["directory_id"],
            ["directory.id"],
            name=op.f("fk_directory_alias_directory_id_directory"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_directory_alias")),
        sa.UniqueConstraint("name", name=op.f("uq_directory_alias_name")),
    )


def downgrade():
    op.drop_table("directory_alias")
