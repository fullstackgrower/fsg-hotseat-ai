"""Seed default interviewer personas.

Revision ID: 002
Revises: 001
Create Date: 2025-12-26

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Note: Default personas are seeded per-profile when a profile is created.
# This migration is a placeholder for any global seed data.
# The actual persona seeding happens in the ProfileService.

def upgrade() -> None:
    # No global seed data needed - personas are created per profile
    pass


def downgrade() -> None:
    pass
