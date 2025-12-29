"""Add session question config fields.

Revision ID: 007
Revises: 006
Create Date: 2024-12-28

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '007'
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add new question generation config columns
    op.add_column(
        'interview_sessions',
        sa.Column('gap_question_tone', sa.String(20), nullable=True, server_default='growth')
    )
    op.add_column(
        'interview_sessions',
        sa.Column('question_distribution', sa.String(20), nullable=True, server_default='balanced')
    )


def downgrade() -> None:
    op.drop_column('interview_sessions', 'question_distribution')
    op.drop_column('interview_sessions', 'gap_question_tone')
