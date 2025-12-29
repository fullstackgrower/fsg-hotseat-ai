"""Add interview mode and persona fields.

Revision ID: 009
Revises: 008
Create Date: 2024-12-28

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '009'
down_revision = '008'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add new persona fields
    op.add_column(
        'interviewer_personas',
        sa.Column('company', sa.String(200), nullable=True)
    )
    op.add_column(
        'interviewer_personas',
        sa.Column('is_template', sa.Boolean(), nullable=False, server_default='0')
    )
    op.add_column(
        'interviewer_personas',
        sa.Column('style_notes', sa.Text(), nullable=True)
    )

    # Add interview_mode to sessions
    op.add_column(
        'interview_sessions',
        sa.Column('interview_mode', sa.String(20), nullable=True, server_default='quick_start')
    )


def downgrade() -> None:
    op.drop_column('interview_sessions', 'interview_mode')
    op.drop_column('interviewer_personas', 'style_notes')
    op.drop_column('interviewer_personas', 'is_template')
    op.drop_column('interviewer_personas', 'company')
