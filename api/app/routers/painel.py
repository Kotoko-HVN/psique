from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_perfil
from app.services import lgpd

router = APIRouter(prefix="/api/painel")


@router.get("/uso")
def uso(dias: int = Query(30, ge=1, le=365), db: Session = Depends(get_db),
        _=Depends(require_perfil("gestor", "encarregado", "admin"))):
    return lgpd.uso(db, dias)
