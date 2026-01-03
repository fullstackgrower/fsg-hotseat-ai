"""Add job_applications table.

Revision ID: 016
Revises: 015
Create Date: 2025-01-02

Stores job applications for tracking the job search process.
Each application can optionally link to a job description for skill matching.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '016'
down_revision = '015'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'job_applications',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('profile_id', sa.String(36), sa.ForeignKey('user_profiles.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('job_description_id', sa.String(36), sa.ForeignKey('job_descriptions.id', ondelete='SET NULL'), nullable=True),
        # Core info
        sa.Column('company', sa.String(200), nullable=False),
        sa.Column('company_url', sa.String(500), nullable=True),
        sa.Column('role', sa.String(200), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='saved'),
        # Application details
        sa.Column('applied_date', sa.String(50), nullable=True),
        sa.Column('source', sa.String(100), nullable=True),
        sa.Column('location', sa.String(200), nullable=True),
        sa.Column('salary_range', sa.String(100), nullable=True),
        sa.Column('salary_expectations', sa.String(100), nullable=True),
        sa.Column('job_posting_url', sa.String(500), nullable=True),
        # Contact info
        sa.Column('contact_name', sa.String(100), nullable=True),
        sa.Column('contact_email', sa.String(200), nullable=True),
        # Notes and activities
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('activities', sa.JSON, nullable=False, server_default='[]'),
        # Timestamps
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('job_applications')
