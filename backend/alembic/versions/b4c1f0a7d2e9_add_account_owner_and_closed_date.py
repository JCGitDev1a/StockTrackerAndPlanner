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

    # Only fix spelling. Other labels, such as "IRA", are left for the user to
    # set, because this migration can't be sure how an account is taxed.
    op.execute(
        "UPDATE accounts SET account_type = lower(trim(account_type)) "
        "WHERE lower(trim(account_type)) IN ('taxable', 'retirement')"
    )


def downgrade() -> None:
    op.drop_column('accounts', 'closed_on')
    op.drop_column('accounts', 'owner_name')
