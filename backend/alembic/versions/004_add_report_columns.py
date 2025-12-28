"""Add strengths, areas_for_improvement, and transcript_summary to performance_reports.

Revision ID: 004
Revises: 003
Create Date: 2025-12-27

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers
revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add new columns to performance_reports table
    op.add_column('performance_reports', sa.Column('strengths', sa.JSON(), nullable=False, server_default='[]'))
    op.add_column('performance_reports', sa.Column('areas_for_improvement', sa.JSON(), nullable=False, server_default='[]'))
    op.add_column('performance_reports', sa.Column('transcript_summary', sa.String(2000), nullable=True))


def downgrade() -> None:
    op.drop_column('performance_reports', 'transcript_summary')
    op.drop_column('performance_reports', 'areas_for_improvement')
    op.drop_column('performance_reports', 'strengths')
