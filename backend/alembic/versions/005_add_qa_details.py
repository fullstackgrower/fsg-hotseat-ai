"""Add qa_details column to performance_reports for per-question analysis.

Revision ID: 005
Revises: 004
Create Date: 2025-12-27

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers
revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add qa_details column to performance_reports table
    op.add_column('performance_reports', sa.Column('qa_details', sa.JSON(), nullable=False, server_default='[]'))


def downgrade() -> None:
    op.drop_column('performance_reports', 'qa_details')
