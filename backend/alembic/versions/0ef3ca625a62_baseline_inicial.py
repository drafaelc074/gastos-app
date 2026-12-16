
"""baseline inicial

Revision ID: 0ef3ca625a62
Revises:
Create Date: 2026-09-14 17:42:41.984137

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0ef3ca625a62"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial database schema."""

    # Usuarios

    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("senha_hash", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_usuarios_id",
        "usuarios",
        ["id"],
        unique=False,
    )

    op.create_index(
        "ix_usuarios_email",
        "usuarios",
        ["email"],
        unique=True,
    )

    # Despesas

    op.create_table(
        "despesas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("descricao", sa.String(), nullable=False),
        sa.Column("valor", sa.Float(), nullable=False),
        sa.Column("categoria", sa.String(), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_despesas_id",
        "despesas",
        ["id"],
        unique=False,
    )

    # Receitas

    op.create_table(
        "receitas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("descricao", sa.String(), nullable=False),
        sa.Column("valor", sa.Float(), nullable=False),
        sa.Column("categoria", sa.String(), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_receitas_id",
        "receitas",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove initial database schema."""

    op.drop_index(
        "ix_receitas_id",
        table_name="receitas",
    )

    op.drop_table("receitas")

    op.drop_index(
        "ix_despesas_id",
        table_name="despesas",
    )

    op.drop_table("despesas")

    op.drop_index(
        "ix_usuarios_email",
        table_name="usuarios",
    )

    op.drop_index(
        "ix_usuarios_id",
        table_name="usuarios",
    )

    op.drop_table("usuarios")
