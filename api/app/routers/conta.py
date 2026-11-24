from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import usuario_atual

router = APIRouter(prefix="/api/conta")


def _meus(db: Session, u: m.Usuario):
    return db.query(m.RegistroConsulta).filter_by(usuario_id=u.id, anonimizado=False)


@router.get("/historico")
def historico(db: Session = Depends(get_db), u: m.Usuario = Depends(usuario_atual)):
    q = _meus(db, u).order_by(m.RegistroConsulta.criado_em.desc()).limit(200)
    return [{"id": r.id, "termo": r.termo, "criado_em": r.criado_em} for r in q]


@router.delete("/historico", status_code=204)
def apagar(db: Session = Depends(get_db), u: m.Usuario = Depends(usuario_atual)):
    _meus(db, u).delete()
    db.commit()
