"""Add enhanced report metrics for STAR analysis, benchmarks, phases.

Revision ID: 006
Revises: 005
Create Date: 2025-12-28

This migration adds new nullable columns to support:
- Communication, problem-solving, leadership scores
- STAR method analysis (JSON)
- Answer structure analysis (JSON)
- Phase-based scoring (JSON)
- Industry benchmarks (JSON)
- Executive summary (text)

All columns are nullable for backward compatibility with existing reports.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers
revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enhanced score columns (0-100 scale)
    op.add_column('performance_reports',
        sa.Column('communication_score', sa.Integer(), nullable=True))
    op.add_column('performance_reports',
        sa.Column('problem_solving_score', sa.Integer(), nullable=True))
    op.add_column('performance_reports',
        sa.Column('leadership_score', sa.Integer(), nullable=True))

    # JSON analysis columns
    op.add_column('performance_reports',
        sa.Column('star_analysis', sa.JSON(), nullable=True))
    op.add_column('performance_reports',
        sa.Column('answer_structure_analysis', sa.JSON(), nullable=True))
    op.add_column('performance_reports',
        sa.Column('phase_scores', sa.JSON(), nullable=True))
    op.add_column('performance_reports',
        sa.Column('industry_benchmarks', sa.JSON(), nullable=True))

    # Executive summary column
    op.add_column('performance_reports',
        sa.Column('executive_summary', sa.String(1000), nullable=True))


def downgrade() -> None:
    op.drop_column('performance_reports', 'executive_summary')
    op.drop_column('performance_reports', 'industry_benchmarks')
    op.drop_column('performance_reports', 'phase_scores')
    op.drop_column('performance_reports', 'answer_structure_analysis')
    op.drop_column('performance_reports', 'star_analysis')
    op.drop_column('performance_reports', 'leadership_score')
    op.drop_column('performance_reports', 'problem_solving_score')
    op.drop_column('performance_reports', 'communication_score')
