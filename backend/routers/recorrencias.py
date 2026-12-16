
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth import get_usuario_atual
from database import get_db
from models import RecorrenciaDB, UsuarioDB

from schemas import (
    RecorrenciaCriar,
    RecorrenciaAtualizar,
    RecorrenciaResposta,
    RecorrenciaStatus,
)

from services.recorrencias import processar_recorrencias


router = APIRouter(
    prefix="/recorrencias",
    tags=["recorrencias"],
)


def buscar_recorrencia(
    recorrencia_id: int,
    usuario_id: int,
    db: Session,
    bloquear: bool = False,
):
    query = db.query(RecorrenciaDB).filter(
        RecorrenciaDB.id == recorrencia_id,
        RecorrenciaDB.usuario_id == usuario_id,
    )

    if bloquear:
        query = query.with_for_update()

    recorrencia = query.first()

    if not recorrencia:
        raise HTTPException(
            status_code=404,
            detail="Recorrencia nao encontrada",
        )

    return recorrencia


@router.post(
    "",
    response_model=RecorrenciaResposta,
    status_code=201,
)
def criar_recorrencia(
    dados: RecorrenciaCriar,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(get_usuario_atual),
):
    recorrencia = RecorrenciaDB(
        **dados.model_dump(),
        usuario_id=usuario.id,
        proxima_execucao=dados.data_inicio,
        ativa=True,
    )

    db.add(recorrencia)
    db.commit()
    db.refresh(recorrencia)

    return recorrencia


@router.get(
    "",
    response_model=list[RecorrenciaResposta],
)
def listar_recorrencias(
    ativa: bool | None = None,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(get_usuario_atual),
):
    query = db.query(RecorrenciaDB).filter(
        RecorrenciaDB.usuario_id == usuario.id
    )

    if ativa is not None:
        query = query.filter(
            RecorrenciaDB.ativa == ativa
        )

    return query.order_by(
        RecorrenciaDB.proxima_execucao,
        RecorrenciaDB.id,
    ).all()


@router.post("/processar")
def processar_lancamentos(
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(get_usuario_atual),
):
    return processar_recorrencias(
        db=db,
        usuario_id=usuario.id,
    )


@router.get(
    "/{recorrencia_id}",
    response_model=RecorrenciaResposta,
)
def consultar_recorrencia(
    recorrencia_id: int,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(get_usuario_atual),
):
    return buscar_recorrencia(
        recorrencia_id,
        usuario.id,
        db,
    )


@router.put(
    "/{recorrencia_id}",
    response_model=RecorrenciaResposta,
)
def atualizar_recorrencia(
    recorrencia_id: int,
    dados: RecorrenciaAtualizar,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(get_usuario_atual),
):
    recorrencia = buscar_recorrencia(
        recorrencia_id,
        usuario.id,
        db,
        bloquear=True,
    )

    if (
        dados.tipo != recorrencia.tipo
        or dados.frequencia != recorrencia.frequencia
        or dados.data_inicio != recorrencia.data_inicio
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "Tipo, frequencia e data inicial nao podem "
                "ser alterados. Crie uma nova recorrencia."
            ),
        )

    recorrencia.descricao = dados.descricao
    recorrencia.valor = dados.valor
    recorrencia.categoria = dados.categoria
    recorrencia.data_fim = dados.data_fim
    recorrencia.ativa = dados.ativa

    if (
        recorrencia.data_fim
        and recorrencia.proxima_execucao
        > recorrencia.data_fim
    ):
        recorrencia.ativa = False

    db.commit()
    db.refresh(recorrencia)

    return recorrencia


@router.patch(
    "/{recorrencia_id}/status",
    response_model=RecorrenciaResposta,
)
def alterar_status_recorrencia(
    recorrencia_id: int,
    dados: RecorrenciaStatus,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(get_usuario_atual),
):
    recorrencia = buscar_recorrencia(
        recorrencia_id,
        usuario.id,
        db,
        bloquear=True,
    )

    if (
        dados.ativa
        and recorrencia.data_fim
        and recorrencia.proxima_execucao
        > recorrencia.data_fim
    ):
        raise HTTPException(
            status_code=400,
            detail="Recorrencia encerrada",
        )

    recorrencia.ativa = dados.ativa

    db.commit()
    db.refresh(recorrencia)

    return recorrencia
