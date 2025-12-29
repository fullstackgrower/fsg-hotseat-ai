"""Add session target_role field.

Revision ID: 008
Revises: 007
Create Date: 2024-12-28

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '008'
down_revision = '007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add target_role column for role-based question generation
    op.add_column(
        'interview_sessions',
        sa.Column('target_role', sa.String(50), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('interview_sessions', 'target_role')
