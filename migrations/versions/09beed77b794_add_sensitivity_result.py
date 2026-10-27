"""add sensitivity_result

Revision ID: 09beed77b794
Revises: 6e01a9dcba16
Create Date: 2026-10-13 14:49:59.425888

"""
from alembic import op
import sqlalchemy as sa


revision = '09beed77b794'
down_revision = '6e01a9dcba16'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('sensitivity_result',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('base_run_id', sa.Integer(), nullable=True),
    sa.Column('delta_equip', sa.Float(), nullable=True),
    sa.Column('delta_income', sa.Float(), nullable=True),
    sa.Column('new_method', sa.String(length=16), nullable=True),
    sa.Column('new_result_x1', sa.Float(), nullable=True),
    sa.Column('new_result_x2', sa.Float(), nullable=True),
    sa.Column('new_result_F', sa.Float(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['base_run_id'], ['run.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('sensitivity_result', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_sensitivity_result_created_at'), ['created_at'], unique=False)


def downgrade():
    with op.batch_alter_table('sensitivity_result', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_sensitivity_result_created_at'))

    op.drop_table('sensitivity_result')
