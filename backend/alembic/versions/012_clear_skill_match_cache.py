"""Clear skill_match_cache to force re-computation with expanded TECH_KEYWORDS.

Revision ID: 012
Revises: 011
Create Date: 2025-12-28

This migration clears the skill_match_cache column on all job descriptions
to force re-computation using the expanded TECH_KEYWORDS list that now
includes 350+ technology keywords instead of the original ~35.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "012"
down_revision: Union[str, None] = "011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Clear skill_match_cache to force re-computation."""
    # Clear all skill_match_cache entries so they get re-computed
    # with the expanded TECH_KEYWORDS list
    op.execute(
        "UPDATE job_descriptions SET skill_match_cache = NULL"
    )


def downgrade() -> None:
    """No downgrade needed - cache will be re-populated automatically."""
    pass
