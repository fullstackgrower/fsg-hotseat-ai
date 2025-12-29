"""Add skill_match_cache to job_descriptions

Revision ID: 011
Revises: 010
Create Date: 2025-12-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '011'
down_revision: Union[str, None] = '010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add skill_match_cache column to job_descriptions
    op.add_column(
        'job_descriptions',
        sa.Column('skill_match_cache', sa.JSON(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('job_descriptions', 'skill_match_cache')
