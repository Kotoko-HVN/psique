from apscheduler.schedulers.background import BackgroundScheduler

from app.db import SessionLocal
from app.services import lgpd


def _anonimizar() -> None:
    with SessionLocal() as db:
        lgpd.anonimizar_vencidos(db)


def iniciar(app) -> BackgroundScheduler:
    """Um único worker uvicorn: o job diário roda uma vez só."""
    sch = BackgroundScheduler(timezone="America/Sao_Paulo")
    sch.add_job(_anonimizar, "cron", hour=3, minute=30, id="anonimizar")
    sch.start()
    app.state.scheduler = sch
    return sch
