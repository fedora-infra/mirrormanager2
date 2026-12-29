"""Host auto_disabled_at

Revision ID: 7d3e9b4a1c52
Revises: 5c1d7a94e2b6
Create Date: 2026-12-29 10:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "7d3e9b4a1c52"
down_revision = "5c1d7a94e2b6"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("host", sa.Column("auto_disabled_at", sa.DateTime(), nullable=True))
    # The crawler wrote this disable_reason when it disabled a host after
    # consecutive crawl failures. The last crawl of such a host is the crawl
    # which disabled it.
    op.execute(
        "UPDATE host SET auto_disabled_at = COALESCE(last_crawled, CURRENT_TIMESTAMP) "
        "WHERE NOT user_active "
        "AND disable_reason LIKE 'Host has been disabled (user_active) after %'"
    )


def downgrade():
    op.drop_column("host", "auto_disabled_at")
