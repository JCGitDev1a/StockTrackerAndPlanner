"""add account owner and closed date

Revision ID: b4c1f0a7d2e9
Revises: da71bbc010e2
Create Date: 2026-12-26 06:40:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b4c1f0a7d2e9'
down_revision = 'da71bbc010e2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('accounts', sa.Column('owner_name', sa.String(length=255), nullable=True))
    op.add_column('accounts', sa.Column('closed_on', sa.Date(), nullable=True))

    # Store known labels in one spelling, so "Roth IRA" and "roth-ira" become
    # "roth_ira". Plain "retirement" isn't specific enough to pick a type for,
    # and other labels are left for the user to change.
    op.execute(
        """
        UPDATE accounts
        SET account_type = known.account_type
        FROM (VALUES
            ('taxable', 'taxable'),
            ('retirement', 'retirement'),
            ('ira', 'ira'),
            ('rothira', 'roth_ira'),
            ('sepira', 'sep_ira'),
            ('401k', '401k'),
            ('roth401k', 'roth_401k'),
            ('pension', 'pension')
        ) AS known (label, account_type)
        WHERE regexp_replace(
            lower(accounts.account_type), '[^a-z0-9]', '', 'g'
        ) = known.label
        """
    )


def downgrade() -> None:
    op.drop_column('accounts', 'closed_on')
    op.drop_column('accounts', 'owner_name')
