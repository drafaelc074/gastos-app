
from calendar import monthrange
from datetime import date, timedelta, datetime
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from models import RecorrenciaDB, DespesaDB, ReceitaDB


LIMITE_PROCESSAMENTO = 1000


def calcular_proxima_data(
    data_atual: date,
    frequencia: str,
    data_inicio: date
) -> date:

    if frequencia == "semanal":
        return data_atual + timedelta(days=7)

    if frequencia == "mensal":

        ano = data_atual.year
        mes = data_atual.month + 1

        if mes > 12:
            mes = 1
            ano += 1

        ultimo_dia = monthrange(ano, mes)[1]
        dia = min(data_inicio.day, ultimo_dia)

        return date(ano, mes, dia)

    if frequencia == "anual":

        ano = data_atual.year + 1
        mes = data_inicio.month

        ultimo_dia = monthrange(ano, mes)[1]
        dia = min(data_inicio.day, ultimo_dia)

        return date(ano, mes, dia)

    raise ValueError("Frequencia de recorrencia invalida")


def gerar_lancamento(
    db: Session,
    recorrencia: RecorrenciaDB,
    data_lancamento: date
) -> bool:

    if recorrencia.tipo == "despesa":
        modelo = DespesaDB
    elif recorrencia.tipo == "receita":
        modelo = ReceitaDB
    else:
        raise ValueError("Tipo de recorrencia invalido")

    existente = (
        db.query(modelo)
        .filter(
            modelo.recorrencia_id == recorrencia.id,
            modelo.data_recorrencia == data_lancamento,
            modelo.usuario_id == recorrencia.usuario_id
        )
        .first()
    )

    if existente:
        return False

    lancamento = modelo(
        descricao=recorrencia.descricao,
        valor=recorrencia.valor,
        categoria=recorrencia.categoria,
        data=data_lancamento,
        usuario_id=recorrencia.usuario_id,
        recorrencia_id=recorrencia.id,
        data_recorrencia=data_lancamento
    )

    db.add(lancamento)
    db.flush()

    return True


def processar_recorrencias(
    db: Session,
    usuario_id: int | None = None,
    data_referencia: date | None = None
) -> dict:

    hoje = data_referencia or datetime.now(
    ZoneInfo("America/Sao_Paulo")
).date()

    query = (
        db.query(RecorrenciaDB)
        .filter(
            RecorrenciaDB.ativa.is_(True),
            RecorrenciaDB.proxima_execucao <= hoje
        )
    )

    if usuario_id is not None:
        query = query.filter(
            RecorrenciaDB.usuario_id == usuario_id
        )

    recorrencias = (
        query
        .order_by(RecorrenciaDB.id)
        .with_for_update()
        .all()
    )

    receitas_geradas = 0
    despesas_geradas = 0
    duplicidades_ignoradas = 0
    recorrencias_encerradas = 0

    try:

        for recorrencia in recorrencias:

            processados = 0

            while (
                recorrencia.proxima_execucao <= hoje
                and recorrencia.ativa
                and processados < LIMITE_PROCESSAMENTO
            ):

                data_lancamento = (
                    recorrencia.proxima_execucao
                )

                if (
                    recorrencia.data_fim
                    and data_lancamento > recorrencia.data_fim
                ):
                    recorrencia.ativa = False
                    recorrencias_encerradas += 1
                    break

                criado = gerar_lancamento(
                    db,
                    recorrencia,
                    data_lancamento
                )

                if criado:

                    if recorrencia.tipo == "despesa":
                        despesas_geradas += 1
                    else:
                        receitas_geradas += 1

                else:
                    duplicidades_ignoradas += 1

                recorrencia.proxima_execucao = (
                    calcular_proxima_data(
                        data_lancamento,
                        recorrencia.frequencia,
                        recorrencia.data_inicio
                    )
                )

                processados += 1

                if (
                    recorrencia.data_fim
                    and recorrencia.proxima_execucao
                    > recorrencia.data_fim
                ):
                    recorrencia.ativa = False
                    recorrencias_encerradas += 1
                    break

            db.flush()

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "receitas_geradas": receitas_geradas,
        "despesas_geradas": despesas_geradas,
        "duplicidades_ignoradas": duplicidades_ignoradas,
        "recorrencias_encerradas": recorrencias_encerradas,
        "total_gerado": (
            receitas_geradas + despesas_geradas
        )
    }
