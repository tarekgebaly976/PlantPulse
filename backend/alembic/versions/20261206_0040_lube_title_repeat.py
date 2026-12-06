"""lubrication work orders: titles written as "Lubrication route X Lubrication route X" (an imported route's name
repeated after its code) keep one copy. Data only.

Revision ID: 0040
Revises: 0039
Create Date: 2026-12-06 09:00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0040"
down_revision: str | None = "0039"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # A title that is one text, a space and the same text again.
    op.execute(
        """
        UPDATE work_orders
           SET title = left(title, (length(title) - 1) / 2)
         WHERE type = 'lubrication'
           AND length(title) % 2 = 1
           AND title = left(title, (length(title) - 1) / 2) || ' ' || left(title, (length(title) - 1) / 2)
        """
    )


def downgrade() -> None:
    pass  # the repeated titles are not brought back
