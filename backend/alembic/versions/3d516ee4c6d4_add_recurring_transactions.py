
"""add recurring transactions

Revision ID: 3d516ee4c6d4
Revises: 0ef3ca625a62
Create Date: 2026-12-11 19:41:49.847938

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "3d516ee4c6d4"
down_revision: Union[str, Sequence[str], None] = "0ef3ca625a62"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "recorrencias",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("descricao", sa.String(), nullable=False),
        sa.Column("valor", sa.Float(), nullable=False),
        sa.Column("categoria", sa.String(), nullable=False),
        sa.Column("tipo", sa.String(), nullable=False),
        sa.Column("frequencia", sa.String(), nullable=False),
        sa.Column("data_inicio", sa.Date(), nullable=False),
        sa.Column("data_fim", sa.Date(), nullable=True),
        sa.Column("proxima_execucao", sa.Date(), nullable=False),
        sa.Column(
            "ativa",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("usuario_id", sa.Integer(), nullable=False),

        sa.CheckConstraint(
            "frequencia IN ('semanal', 'mensal', 'anual')",
            name="ck_recorrencia_frequencia",
        ),
        sa.CheckConstraint(
            "tipo IN ('receita', 'despesa')",
            name="ck_recorrencia_tipo",
        ),
        sa.CheckConstraint(
            "data_fim IS NULL OR data_fim >= data_inicio",
            name="ck_recorrencia_datas",
        ),
        sa.CheckConstraint(
            "valor > 0",
            name="ck_recorrencia_valor",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name="fk_recorrencias_usuario_id",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_recorrencias_id"),
        "recorrencias",
        ["id"],
        unique=False,
    )

    op.create_index(
        op.f("ix_recorrencias_usuario_id"),
        "recorrencias",
        ["usuario_id"],
        unique=False,
    )

    # Despesas

    op.add_column(
        "despesas",
        sa.Column("recorrencia_id", sa.Integer(), nullable=True),
    )

    op.add_column(
        "despesas",
        sa.Column("data_recorrencia", sa.Date(), nullable=True),
    )

    op.create_index(
        op.f("ix_despesas_recorrencia_id"),
        "despesas",
        ["recorrencia_id"],
        unique=False,
    )

    op.create_unique_constraint(
        "uq_despesa_recorrencia_data",
        "despesas",
        ["recorrencia_id", "data_recorrencia"],
    )

    op.create_foreign_key(
        "fk_despesas_recorrencia_id",
        "despesas",
        "recorrencias",
        ["recorrencia_id"],
        ["id"],
    )

    # Receitas

    op.add_column(
        "receitas",
        sa.Column("recorrencia_id", sa.Integer(), nullable=True),
    )

    op.add_column(
        "receitas",
        sa.Column("data_recorrencia", sa.Date(), nullable=True),
    )

    op.create_index(
        op.f("ix_receitas_recorrencia_id"),
        "receitas",
        ["recorrencia_id"],
        unique=False,
    )

    op.create_unique_constraint(
        "uq_receita_recorrencia_data",
        "receitas",
        ["recorrencia_id", "data_recorrencia"],
    )

    op.create_foreign_key(
        "fk_receitas_recorrencia_id",
        "receitas",
        "recorrencias",
        ["recorrencia_id"],
        ["id"],
    )


def downgrade() -> None:
    """Downgrade schema."""

    # Receitas

    op.drop_constraint(
        "fk_receitas_recorrencia_id",
        "receitas",
        type_="foreignkey",
    )

    op.drop_constraint(
        "uq_receita_recorrencia_data",
        "receitas",
        type_="unique",
    )

    op.drop_index(
        op.f("ix_receitas_recorrencia_id"),
        table_name="receitas",
    )

    op.drop_column("receitas", "data_recorrencia")
    op.drop_column("receitas", "recorrencia_id")

    # Despesas

    op.drop_constraint(
        "fk_despesas_recorrencia_id",
        "despesas",
        type_="foreignkey",
    )

    op.drop_constraint(
        "uq_despesa_recorrencia_data",
        "despesas",
        type_="unique",
    )

    op.drop_index(
        op.f("ix_despesas_recorrencia_id"),
        table_name="despesas",
    )

    op.drop_column("despesas", "data_recorrencia")
    op.drop_column("despesas", "recorrencia_id")

    # Recorrencias

    op.drop_index(
        op.f("ix_recorrencias_usuario_id"),
        table_name="recorrencias",
    )

    op.drop_index(
        op.f("ix_recorrencias_id"),
        table_name="recorrencias",
    )

    op.drop_table("recorrencias")
