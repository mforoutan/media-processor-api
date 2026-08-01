"""alter jobstatus enum

Revision ID: aec73e0431de
Revises: db08a2b73979
Create Date: 2026-08-01 14:47:21.423991

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = 'aec73e0431de'
down_revision: Union[str, Sequence[str], None] = 'db08a2b73979'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("ALTER TYPE jobstatus ADD VALUE IF NOT EXISTS 'pending'")
    op.execute("ALTER TYPE jobstatus ADD VALUE IF NOT EXISTS 'processing'")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("ALTER TYPE jobstatus RENAME TO jobstatus_old")
    sa.Enum('failed', 'queued', 'finished', name='jobstatus').create(
        op.get_bind()
    )
    op.execute(
        """
        ALTER TABLE job
        ALTER COLUMN status TYPE jobstatus
        USING CASE
            WHEN status::text = 'pending' THEN 'queued'
            WHEN status::text = 'processing' THEN 'finished'
            ELSE status::text
        END::jobstatus
        """
    )
    op.execute("DROP TYPE jobstatus_old")
