"""create goals

Revision ID: c7e2a91d4b56
Revises: b4c1f0a7d2e9
Create Date: 2026-12-27 07:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c7e2a91d4b56'
down_revision = 'b4c1f0a7d2e9'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'goals',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('account_id', sa.UUID(), nullable=False),
        sa.Column('security_id', sa.UUID(), nullable=True),
        sa.Column('measure', sa.String(length=30), nullable=False),
        sa.Column('target', sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['account_id'], ['accounts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['security_id'], ['securities.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_goals_account_id'), 'goals', ['account_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_goals_account_id'), table_name='goals')
    op.drop_table('goals')
