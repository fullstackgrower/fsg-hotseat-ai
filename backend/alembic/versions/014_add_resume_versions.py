"""Add resume_versions table for version history and tracking.

Revision ID: 014
Revises: 013
Create Date: 2024-12-31

This migration creates a table to store multiple resume versions per profile,
enabling version history, ATS-optimized versions, and tailored resumes.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '014'
down_revision = '013'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create resume_versions table
    op.create_table(
        'resume_versions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column(
            'profile_id',
            sa.String(36),
            sa.ForeignKey('user_profiles.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('source', sa.String(50), nullable=False, server_default='uploaded'),
        sa.Column('is_default', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column(
            'job_description_id',
            sa.String(36),
            sa.ForeignKey('job_descriptions.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column('raw_text', sa.Text(), nullable=False),
        sa.Column('parsed_data', sa.JSON(), nullable=True),
        sa.Column('extracted_skills', sa.JSON(), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
    )

    # Create indexes for efficient querying
    op.create_index('idx_resume_versions_profile', 'resume_versions', ['profile_id'])
    op.create_index(
        'idx_resume_versions_profile_default',
        'resume_versions',
        ['profile_id', 'is_default'],
    )


def downgrade() -> None:
    op.drop_index('idx_resume_versions_profile_default', table_name='resume_versions')
    op.drop_index('idx_resume_versions_profile', table_name='resume_versions')
    op.drop_table('resume_versions')
