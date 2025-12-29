"""Add frame_number to video_snapshots

Revision ID: 013
Revises: 012
Create Date: 2025-12-29
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "013"
down_revision = "012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add frame_number column to video_snapshots
    op.add_column(
        "video_snapshots",
        sa.Column("frame_number", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("video_snapshots", "frame_number")
