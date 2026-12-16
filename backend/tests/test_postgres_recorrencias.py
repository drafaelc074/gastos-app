
import os

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from models import (
    UsuarioDB,
    RecorrenciaDB,
    DespesaDB,
    ReceitaDB,
)

from services.recorrencias import (
    processar_recorrencias,
    gerar_lancamento,
)


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL nao configurada",
)


@pytest.fixture
def session_factory():
    engine = create_engine(
        TEST_DATABASE_URL,
        pool_size=10,
        max_overflow=5,
        pool_pre_ping=True,
    )

    # Protecao contra uso acidental do banco principal
    if engine.url.get_backend_name() != "postgresql":
        engine.dispose()
        pytest.fail("O banco de testes deve ser PostgreSQL")

    if engine.url.database != "gastos_test":
        engine.dispose()
        pytest.fail("Utilize exclusivamente o banco gastos_test")

    factory = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
    )

    try:
        yield factory
    finally:
        engine.dispose()


@pytest.fixture
def usuario_id(session_factory):
    with session_factory() as db:
        usuario = UsuarioDB(
            nome="Teste PostgreSQL",
            email=f"postgres-{uuid4().hex}@teste.com",
            senha_hash="hash-apenas-para-teste",
        )

        db.add(usuario)
        db.commit()
        db.refresh(usuario)

        identificador = usuario.id

    try:
        yield identificador

    finally:
        with session_factory() as db:

            db.query(DespesaDB).filter_by(
                usuario_id=identificador
            ).delete(synchronize_session=False)

            db.query(ReceitaDB).filter_by(
                usuario_id=identificador
            ).delete(synchronize_session=False)

            db.query(RecorrenciaDB).filter_by(
                usuario_id=identificador
            ).delete(synchronize_session=False)

            db.query(UsuarioDB).filter_by(
                id=identificador
            ).delete(synchronize_session=False)

            db.commit()


def criar_recorrencia(
    session_factory,
    usuario_id,
    tipo="despesa",
):
    hoje = datetime.now(
        ZoneInfo("America/Sao_Paulo")
    ).date()

    ontem = hoje - timedelta(days=1)

    with session_factory() as db:

        recorrencia = RecorrenciaDB(
            descricao="Teste Concorrencia",
            valor=150.00,
            categoria="Teste",
            tipo=tipo,
            frequencia="mensal",
            data_inicio=ontem,
            data_fim=None,
            proxima_execucao=ontem,
            ativa=True,
            usuario_id=usuario_id,
        )

        db.add(recorrencia)
        db.commit()
        db.refresh(recorrencia)

        return recorrencia.id


def executar_simultaneamente(
    session_factory,
    usuario_id,
    quantidade=5,
):
    barreira = Barrier(quantidade)

    def executar():

        with session_factory() as db:

            barreira.wait(timeout=20)

            resultado = processar_recorrencias(
                db=db,
                usuario_id=usuario_id,
            )

            return resultado

    with ThreadPoolExecutor(
        max_workers=quantidade
    ) as executor:

        futures = [
            executor.submit(executar)
            for _ in range(quantidade)
        ]

        return [
            future.result(timeout=60)
            for future in futures
        ]


# ==========================================
# TESTES DE CONCORRENCIA
# ==========================================

@pytest.mark.parametrize(
    "tipo,modelo",
    [
        ("despesa", DespesaDB),
        ("receita", ReceitaDB),
    ],
)
def test_processamento_simultaneo(
    session_factory,
    usuario_id,
    tipo,
    modelo,
):
    recorrencia_id = criar_recorrencia(
        session_factory,
        usuario_id,
        tipo,
    )

    resultados = executar_simultaneamente(
        session_factory,
        usuario_id,
    )

    total = sum(
        resultado["total_gerado"]
        for resultado in resultados
    )

    assert total == 1

    with session_factory() as db:

        lancamentos = db.query(modelo).filter_by(
            recorrencia_id=recorrencia_id
        ).all()

        assert len(lancamentos) == 1
        assert lancamentos[0].valor == 150.00
        assert lancamentos[0].usuario_id == usuario_id


# ==========================================
# IDEMPOTENCIA
# ==========================================

def test_idempotencia_postgresql(
    session_factory,
    usuario_id,
):
    recorrencia_id = criar_recorrencia(
        session_factory,
        usuario_id,
    )

    for tentativa in range(5):

        with session_factory() as db:

            resultado = processar_recorrencias(
                db=db,
                usuario_id=usuario_id,
            )

            esperado = 1 if tentativa == 0 else 0

            assert resultado["total_gerado"] == esperado

    with session_factory() as db:

        quantidade = db.query(DespesaDB).filter_by(
            recorrencia_id=recorrencia_id
        ).count()

        assert quantidade == 1


# ==========================================
# CONSTRAINT DE UNICIDADE
# ==========================================

def test_constraint_impede_duplicidade(
    session_factory,
    usuario_id,
):
    recorrencia_id = criar_recorrencia(
        session_factory,
        usuario_id,
    )

    with session_factory() as db:

        processar_recorrencias(
            db=db,
            usuario_id=usuario_id,
        )

        original = db.query(DespesaDB).filter_by(
            recorrencia_id=recorrencia_id
        ).one()

        duplicada = DespesaDB(
            descricao=original.descricao,
            valor=original.valor,
            categoria=original.categoria,
            data=original.data,
            usuario_id=usuario_id,
            recorrencia_id=recorrencia_id,
            data_recorrencia=original.data_recorrencia,
        )

        db.add(duplicada)

        with pytest.raises(IntegrityError):
            db.commit()

        db.rollback()

        quantidade = db.query(DespesaDB).filter_by(
            recorrencia_id=recorrencia_id
        ).count()

        assert quantidade == 1


# ==========================================
# ROLLBACK DE TRANSACAO
# ==========================================

def test_rollback_preserva_consistencia(
    session_factory,
    usuario_id,
):
    recorrencia_id = criar_recorrencia(
        session_factory,
        usuario_id,
    )

    with session_factory() as db:

        recorrencia = db.get(
            RecorrenciaDB,
            recorrencia_id,
        )

        data_original = recorrencia.proxima_execucao

        gerar_lancamento(
            db,
            recorrencia,
            data_original,
        )

        recorrencia.proxima_execucao = (
            data_original + timedelta(days=30)
        )

        db.flush()

        # Simular falha antes do commit
        db.rollback()

    with session_factory() as db:

        recorrencia = db.get(
            RecorrenciaDB,
            recorrencia_id,
        )

        quantidade = db.query(DespesaDB).filter_by(
            recorrencia_id=recorrencia_id
        ).count()

        assert quantidade == 0

        assert (
            recorrencia.proxima_execucao
            == data_original
        )

        resultado = processar_recorrencias(
            db=db,
            usuario_id=usuario_id,
        )

        assert resultado["total_gerado"] == 1
