"""add_question_type_weights_to_session

Revision ID: 528a859ae236
Revises: 924ea0a3c43c
Create Date: 2025-12-30 21:24:48.491818

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '528a859ae236'
down_revision: Union[str, None] = '924ea0a3c43c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'interview_sessions',
        sa.Column('question_type_weights', sa.String(500), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('interview_sessions', 'question_type_weights')
