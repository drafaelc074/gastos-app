
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    true,
)
from database import Base


class UsuarioDB(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    senha_hash = Column(String, nullable=False)


class RecorrenciaDB(Base):
    __tablename__ = "recorrencias"

    id = Column(Integer, primary_key=True, index=True)
    descricao = Column(String, nullable=False)
    valor = Column(Float, nullable=False)
    categoria = Column(String, nullable=False)
    tipo = Column(String, nullable=False)
    frequencia = Column(String, nullable=False)

    data_inicio = Column(Date, nullable=False)
    data_fim = Column(Date, nullable=True)
    proxima_execucao = Column(Date, nullable=False)

    ativa = Column(
        Boolean,
        default=True,
        server_default=true(),
        nullable=False
    )

    usuario_id = Column(
    Integer,
    ForeignKey(
        "usuarios.id",
        name="fk_recorrencias_usuario_id"
    ),
    nullable=False,
    index=True
)

    __table_args__ = (
        CheckConstraint(
            "tipo IN ('receita', 'despesa')",
            name="ck_recorrencia_tipo"
        ),
        CheckConstraint(
            "frequencia IN ('semanal', 'mensal', 'anual')",
            name="ck_recorrencia_frequencia"
        ),
        CheckConstraint(
            "valor > 0",
            name="ck_recorrencia_valor"
        ),
        CheckConstraint(
            "data_fim IS NULL OR data_fim >= data_inicio",
            name="ck_recorrencia_datas"
        ),
    )


class DespesaDB(Base):
    __tablename__ = "despesas"

    id = Column(Integer, primary_key=True, index=True)
    descricao = Column(String, nullable=False)
    valor = Column(Float, nullable=False)
    categoria = Column(String, nullable=False)
    data = Column(Date, nullable=False)

    usuario_id = Column(
        Integer,
        ForeignKey("usuarios.id"),
        nullable=False
    )

    recorrencia_id = Column(
    Integer,
    ForeignKey(
        "recorrencias.id",
        name="fk_despesas_recorrencia_id"
    ),
    nullable=True,
    index=True
)

    data_recorrencia = Column(Date, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "recorrencia_id",
            "data_recorrencia",
            name="uq_despesa_recorrencia_data"
        ),
    )


class ReceitaDB(Base):
    __tablename__ = "receitas"

    id = Column(Integer, primary_key=True, index=True)
    descricao = Column(String, nullable=False)
    valor = Column(Float, nullable=False)
    categoria = Column(String, nullable=False)
    data = Column(Date, nullable=False)

    usuario_id = Column(
        Integer,
        ForeignKey("usuarios.id"),
        nullable=False
    )

    recorrencia_id = Column(
    Integer,
    ForeignKey(
        "recorrencias.id",
        name="fk_receitas_recorrencia_id"
    ),
    nullable=True,
    index=True
)

    data_recorrencia = Column(Date, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "recorrencia_id",
            "data_recorrencia",
            name="uq_receita_recorrencia_data"
        ),
    )
