# phase: expand
"""Rewizja bazowa schematu identity.

Rewizja: 0001
Poprzednia: brak
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Schemat `identity` zakłada środowisko Alembic; tabele dodają kolejne rewizje."""


def downgrade() -> None:
    """Rewizja bazowa nie zmienia struktury."""
