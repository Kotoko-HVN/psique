from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import require_perfil

router = APIRouter(prefix="/api")
curador = require_perfil("curador", "admin")


class EixoIn(BaseModel):
    nome: str | None = None
    descricao: str | None = None


class ClassificacaoIn(BaseModel):
    publicacao_id: int
    eixo_id: int


class PublicacaoIn(BaseModel):
    titulo: str | None = None
    url_oficial: str | None = Field(None, max_length=500, pattern=r"^https?://")
    data_site: date | None = None
    data_obra: str | None = None
    data_conferencia_fonte: date | None = None
    obra_id: int | None = None
    edicao: int | None = None
    categorias: list[int] | None = None


class LeiIn(BaseModel):
    situacao: Literal["não conferida", "em vigor", "revogada", "alterada"]
    data_conferencia: date
    ementa: str | None = None


@router.post("/eixos", status_code=201)
def criar_eixo(d: EixoIn, db: Session = Depends(get_db), _=Depends(curador)):
    if not d.nome or not d.nome.strip():
        raise HTTPException(422, "Nome obrigatório.")
    if db.query(m.EixoTematico).filter_by(nome=d.nome.strip()).first():
        raise HTTPException(409, "Eixo já existe.")
    e = m.EixoTematico(nome=d.nome.strip(), descricao=d.descricao)
    db.add(e)
    db.commit()
    return {"id": e.id, "nome": e.nome, "descricao": e.descricao}


@router.patch("/eixos/{eid}")
def alterar_eixo(eid: int, d: EixoIn, db: Session = Depends(get_db), _=Depends(curador)):
    e = db.get(m.EixoTematico, eid)
    if not e:
        raise HTTPException(404, "Eixo não encontrado.")
    if d.nome is not None:
        nome = d.nome.strip()
        if not nome:
            raise HTTPException(422, "Nome obrigatório.")
        if db.query(m.EixoTematico).filter(m.EixoTematico.nome == nome,
                                           m.EixoTematico.id != eid).first():
            raise HTTPException(409, "Eixo já existe.")
        e.nome = nome
    if d.descricao is not None:
        e.descricao = d.descricao
    db.commit()
    return {"id": e.id, "nome": e.nome, "descricao": e.descricao}


@router.post("/classificacoes", status_code=201)
def classificar(d: ClassificacaoIn, db: Session = Depends(get_db),
                u: m.Usuario = Depends(curador)):
    if not db.get(m.Publicacao, d.publicacao_id) or not db.get(m.EixoTematico, d.eixo_id):
        raise HTTPException(404, "Publicação ou eixo não encontrado.")
    c = db.query(m.ClassificacaoEixo).filter_by(publicacao_id=d.publicacao_id,
                                                eixo_id=d.eixo_id).first()
    if not c:
        c = m.ClassificacaoEixo(publicacao_id=d.publicacao_id, eixo_id=d.eixo_id)
        db.add(c)
    c.origem, c.situacao = "curador", "confirmada"
    c.revisado_por, c.revisado_em = u.id, datetime.now(timezone.utc)
    db.commit()
    return {"id": c.id, "origem": c.origem, "situacao": c.situacao}


@router.get("/curadoria/sugestoes")
def sugestoes(db: Session = Depends(get_db), _=Depends(curador)):
    q = db.query(m.ClassificacaoEixo, m.Publicacao.titulo, m.EixoTematico).join(
        m.Publicacao, m.Publicacao.id == m.ClassificacaoEixo.publicacao_id).join(
        m.EixoTematico, m.EixoTematico.id == m.ClassificacaoEixo.eixo_id).filter(
        m.ClassificacaoEixo.situacao == "sugerida").order_by(m.ClassificacaoEixo.id)
    return [{"id": c.id, "publicacao_id": c.publicacao_id, "titulo": t,
             "eixo": {"id": e.id, "nome": e.nome}, "origem": c.origem, "situacao": c.situacao,
             "criado_em": c.criado_em} for c, t, e in q]


def _revisar(cid: int, situacao: str, db: Session, u: m.Usuario) -> dict:
    c = db.get(m.ClassificacaoEixo, cid)
    if not c:
        raise HTTPException(404, "Sugestão não encontrada.")
    if c.situacao != "sugerida":
        raise HTTPException(409, "Só sugestões pendentes podem ser revisadas.")
    c.situacao, c.revisado_por, c.revisado_em = situacao, u.id, datetime.now(timezone.utc)
    db.commit()
    return {"id": c.id, "situacao": c.situacao}


@router.post("/classificacoes/{cid}/confirmar")
def confirmar(cid: int, db: Session = Depends(get_db), u: m.Usuario = Depends(curador)):
    return _revisar(cid, "confirmada", db, u)


@router.post("/classificacoes/{cid}/rejeitar")
def rejeitar(cid: int, db: Session = Depends(get_db), u: m.Usuario = Depends(curador)):
    return _revisar(cid, "rejeitada", db, u)


@router.get("/obras")
def obras(db: Session = Depends(get_db), _=Depends(curador)):
    pubs = db.query(m.Publicacao).filter(m.Publicacao.obra_id.isnot(None)).order_by(
        m.Publicacao.edicao).all()
    return [{"id": o.id, "nome": o.titulo,
             "publicacoes": [{"id": p.id, "titulo": p.titulo, "edicao": p.edicao}
                             for p in pubs if p.obra_id == o.id]}
            for o in db.query(m.Obra).order_by(m.Obra.titulo)]


@router.patch("/publicacoes/{pid}")
def alterar_publicacao(pid: int, d: PublicacaoIn, db: Session = Depends(get_db),
                       _=Depends(curador)):
    p = db.get(m.Publicacao, pid)
    if not p:
        raise HTTPException(404, "Publicação não encontrada.")
    campos = d.model_dump(exclude_unset=True)
    cats = campos.pop("categorias", None)
    if any(campos.get(k, 1) is None for k in ("titulo", "data_conferencia_fonte", "edicao")):
        raise HTTPException(422, "Campo obrigatório não pode ser nulo.")
    if campos.get("obra_id") and not db.get(m.Obra, campos["obra_id"]):
        raise HTTPException(422, "Obra inválida.")
    if cats is not None and db.query(func.count(m.CategoriaFonte.id)).filter(
            m.CategoriaFonte.id.in_(cats)).scalar() != len(set(cats)):
        raise HTTPException(422, "Categoria inválida.")
    obra_antiga = p.obra_id
    for k, v in campos.items():
        setattr(p, k, v)
    if cats is not None:
        db.query(m.PublicacaoCategoria).filter_by(publicacao_id=pid).delete()
        db.add_all(m.PublicacaoCategoria(publicacao_id=pid, categoria_id=c) for c in set(cats))
    db.flush()
    if "obra_id" in campos or "edicao" in campos:
        m.recalcular_edicao_atual(db, p.obra_id)
        if obra_antiga != p.obra_id:
            m.recalcular_edicao_atual(db, obra_antiga)
    db.commit()
    return {"id": p.id, "titulo": p.titulo}


@router.get("/curadoria/leis-pendentes")
def leis_pendentes(db: Session = Depends(get_db), _=Depends(curador)):
    q = db.query(m.Lei, func.count(m.CitacaoLei.id),
                 func.count(func.distinct(m.VersaoArquivo.publicacao_id))).outerjoin(
        m.CitacaoLei, m.CitacaoLei.lei_id == m.Lei.id).outerjoin(
        m.Pagina, m.Pagina.id == m.CitacaoLei.pagina_id).outerjoin(
        m.VersaoArquivo, m.VersaoArquivo.id == m.Pagina.versao_id).filter(
        m.Lei.publicacao_id.is_(None)).group_by(m.Lei.id).order_by(
        func.count(m.CitacaoLei.id).desc(), m.Lei.numero)
    return [{"numero": x.numero, "ano": x.ano, "total_paginas": pg, "total_publicacoes": pb,
             "situacao": x.situacao_vigencia} for x, pg, pb in q]


@router.patch("/leis/{numero}")
def alterar_lei(numero: int, d: LeiIn, db: Session = Depends(get_db), _=Depends(curador)):
    leis = db.query(m.Lei).filter_by(numero=numero, tipo_norma="Lei").all()
    if not leis:
        raise HTTPException(404, "Lei não encontrada.")
    for x in leis:
        x.situacao_vigencia, x.data_conferencia = d.situacao, d.data_conferencia
        if d.ementa is not None:
            x.ementa = d.ementa
    db.commit()
    return {"numero": numero, "situacao": d.situacao, "data_conferencia": d.data_conferencia}
