"""add publication points eligibility marker

Revision ID: 905fdefb9dc3
Revises: 5ed825275baf
Create Date: 2026-12-10 12:13:58.444587

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '905fdefb9dc3'
down_revision = '5ed825275baf'
branch_labels = None
depends_on = None


def upgrade():
    # Add the field temporarily as nullable.
    with op.batch_alter_table('writings', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'publication_points_closed',
                sa.Boolean(),
                nullable=True,
            )
        )

    # Close reward eligibility for every writing that already exists.
    op.execute(
        sa.text(
            "UPDATE writings "
            "SET publication_points_closed = TRUE"
        )
    )

    # Future writings default to reward-eligible.
    with op.batch_alter_table('writings', schema=None) as batch_op:
        batch_op.alter_column(
            'publication_points_closed',
            existing_type=sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        )


def downgrade():
    with op.batch_alter_table('writings', schema=None) as batch_op:
        batch_op.drop_column('publication_points_closed')
