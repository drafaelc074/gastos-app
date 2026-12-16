
import logging
import os
import signal
from datetime import datetime
from threading import Event
from zoneinfo import ZoneInfo

from database import SessionLocal
from services.recorrencias import processar_recorrencias


logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | %(levelname)s | %(message)s"
    ),
)

logger = logging.getLogger("gastos-worker")

INTERVALO = int(
    os.getenv("WORKER_INTERVAL_SECONDS", "60")
)

if INTERVALO <= 0:
    raise ValueError(
        "WORKER_INTERVAL_SECONDS deve ser positivo"
    )

FUSO_HORARIO = ZoneInfo("America/Sao_Paulo")

stop_event = Event()


def encerrar_worker(signum, frame):
    logger.info("Solicitacao de encerramento recebida")
    stop_event.set()


def executar_worker():

    logger.info("Worker de recorrencias iniciado")

    logger.info(
        "Intervalo de processamento: %s segundos",
        INTERVALO,
    )

    while not stop_event.is_set():

        try:

            with SessionLocal() as db:

                hoje = datetime.now(
                    FUSO_HORARIO
                ).date()

                resultado = processar_recorrencias(
                    db=db,
                    data_referencia=hoje,
                )

                logger.info(
                    "Processamento concluido: %s",
                    resultado,
                )

        except Exception:

            logger.exception(
                "Erro no processamento de recorrencias"
            )

        stop_event.wait(INTERVALO)

    logger.info("Worker encerrado com sucesso")


if __name__ == "__main__":

    signal.signal(
        signal.SIGTERM,
        encerrar_worker,
    )

    signal.signal(
        signal.SIGINT,
        encerrar_worker,
    )

    executar_worker()
