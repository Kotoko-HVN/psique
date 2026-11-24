from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import require_perfil

router = APIRouter(prefix="/api/admin")


class Alteracao(BaseModel):
    perfil: Literal["estudante", "profissional", "curador", "gestor", "encarregado",
                    "admin"] | None = None
    ativo: bool | None = None


def _linha(u: m.Usuario, db: Session) -> dict:
    mun = db.get(m.Municipio, u.municipio_id) if u.municipio_id else None
    return {"id": u.id, "nome": u.nome, "email": u.email, "perfil": u.perfil, "ativo": u.ativo,
            "municipio_id": u.municipio_id,
            "municipio": mun.nome if mun else None, "criado_em": u.criado_em}


@router.get("/usuarios")
def listar(db: Session = Depends(get_db), _=Depends(require_perfil("admin"))):
    return [_linha(u, db) for u in db.query(m.Usuario).order_by(m.Usuario.id)]


@router.patch("/usuarios/{uid}")
def alterar(uid: int, d: Alteracao, db: Session = Depends(get_db),
            adm: m.Usuario = Depends(require_perfil("admin"))):
    u = db.get(m.Usuario, uid)
    if not u:
        raise HTTPException(404, "Usuário não encontrado.")
    if u.id == adm.id and (d.ativo is False or (d.perfil and d.perfil != "admin")):
        raise HTTPException(400, "O administrador não pode se rebaixar ou desativar.")
    mudou = (d.perfil is not None and d.perfil != u.perfil) or         (d.ativo is not None and d.ativo != u.ativo)
    if d.perfil is not None:
        u.perfil = d.perfil
    if d.ativo is not None:
        u.ativo = d.ativo
    if mudou:
        u.versao_sessao += 1  # derruba as sessões abertas
    db.commit()
    return _linha(u, db)
