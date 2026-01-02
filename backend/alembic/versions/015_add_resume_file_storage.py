"""Add file storage columns to resume_versions.

Revision ID: 015
Revises: 014, 528a859ae236
Create Date: 2025-01-02

This migration adds file_path and original_filename columns to resume_versions
for storing resume files on disk in the profile's resumes directory.

This also merges the two parallel branches (014 and 528a859ae236).
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '015'
down_revision = ('014', '528a859ae236')  # Merge two branches
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add file_path column for storing path to resume file
    op.add_column(
        'resume_versions',
        sa.Column('file_path', sa.String(500), nullable=True),
    )
    # Add original_filename column for preserving upload filename
    op.add_column(
        'resume_versions',
        sa.Column('original_filename', sa.String(255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('resume_versions', 'original_filename')
    op.drop_column('resume_versions', 'file_path')
