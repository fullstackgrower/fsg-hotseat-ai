"""Add resume_data_cache to user_profiles.

Revision ID: 010
Revises: 009
Create Date: 2024-12-28

This migration adds a JSON column to cache the full parsed resume data,
including enhanced skills with categories and proficiency levels.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '010'
down_revision = '009'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add resume_data_cache column to user_profiles
    # This stores the complete ResumeData.to_dict() for efficient reuse
    op.add_column(
        'user_profiles',
        sa.Column('resume_data_cache', sa.JSON(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('user_profiles', 'resume_data_cache')
