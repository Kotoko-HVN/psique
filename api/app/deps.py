from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.seguranca import ler_cookie


def usuario_atual(request: Request, db: Session = Depends(get_db)) -> m.Usuario:
    par = ler_cookie(request.cookies.get("psique_sessao", ""))
    u = db.get(m.Usuario, par[0]) if par else None
    if not u or not u.ativo or u.versao_sessao != par[1]:
        raise HTTPException(401, "Sessão inválida ou expirada.")
    return u


def require_perfil(*perfis: str):
    def checar(u: m.Usuario = Depends(usuario_atual)) -> m.Usuario:
        if u.perfil not in perfis:
            raise HTTPException(403, "Sem permissão.")
        return u
    return checar
