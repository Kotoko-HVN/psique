import re
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import usuario_atual
from app.seguranca import MAX_AGE, criar_cookie, hash_senha, verificar_senha

router = APIRouter(prefix="/api")

# shortcut: em memória, zera ao reiniciar; trocar por tabela se houver >1 worker
tentativas: dict[str, list[float]] = {}
LIMITE, JANELA = 10, 300
_FALSO = hash_senha("senha-inexistente")  # iguala o tempo de resposta de e-mail desconhecido
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Cadastro(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    email: str
    senha: str = Field(min_length=10, max_length=200)
    perfil: Literal["estudante", "profissional"]
    municipio_id: int

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL.match(v):
            raise ValueError("e-mail inválido")
        return v


class Entrar(BaseModel):
    email: str = Field(max_length=254)
    senha: str = Field(max_length=256)


def _publico(u: m.Usuario) -> dict:
    return {"id": u.id, "nome": u.nome, "email": u.email, "perfil": u.perfil,
            "municipio_id": u.municipio_id}


@router.post("/auth/cadastro", status_code=201)
def cadastro(d: Cadastro, db: Session = Depends(get_db)):
    if not db.get(m.Municipio, d.municipio_id):
        raise HTTPException(422, "Município inválido.")
    u = m.Usuario(nome=d.nome.strip(), email=d.email, senha_hash=hash_senha(d.senha),
                  perfil=d.perfil, municipio_id=d.municipio_id)
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "E-mail já cadastrado.")
    return _publico(u)


@router.post("/auth/entrar")
def entrar(d: Entrar, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "?"
    agora = time.time()
    for k in [k for k, v in tentativas.items() if not v or agora - v[-1] >= JANELA]:
        del tentativas[k]  # poda IPs sem falha recente
    recentes = [t for t in tentativas.get(ip, []) if agora - t < JANELA]
    if len(recentes) >= LIMITE:
        raise HTTPException(429, "Muitas tentativas. Aguarde alguns minutos.")
    u = db.query(m.Usuario).filter(func.lower(m.Usuario.email) == d.email.strip().lower()).first()
    ok = verificar_senha(u.senha_hash if u else _FALSO, d.senha)
    if not (u and ok and u.ativo):
        tentativas[ip] = recentes + [agora]  # só falhas contam; sucesso não zera
        raise HTTPException(401, "E-mail ou senha incorretos.")
    response.set_cookie("psique_sessao", criar_cookie(u.id, u.versao_sessao), max_age=MAX_AGE,
                        httponly=True, secure=True, samesite="lax", path="/")
    return _publico(u)


@router.post("/auth/sair")
def sair(response: Response):
    response.delete_cookie("psique_sessao", path="/", secure=True, httponly=True, samesite="lax")
    return {"ok": True}


@router.get("/auth/eu")
def eu(response: Response, u: m.Usuario = Depends(usuario_atual)):
    response.headers["Cache-Control"] = "no-store"  # identidade nunca vem de cache
    return _publico(u)


@router.get("/municipios")
def municipios(q: str = "", db: Session = Depends(get_db)):
    consulta = db.query(m.Municipio)
    if q.strip():
        esc = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        consulta = consulta.filter(func.unaccent(m.Municipio.nome).ilike(
            func.unaccent(f"%{esc}%")))
    return [{"id": x.id, "nome": x.nome} for x in consulta.order_by(m.Municipio.nome).limit(20)]
