import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import usuario_atual
from app.services import citacao

router = APIRouter(prefix="/api", dependencies=[Depends(usuario_atual)])
VERSOES = Path(os.environ.get("VERSOES_DIR", "/versoes"))  # `<sha256>.pdf`, imutável


def _nome(o) -> dict | None:
    return {"id": o.id, "nome": o.nome} if o else None


def _vigente(db: Session, pub_id: int) -> m.VersaoArquivo | None:
    return db.query(m.VersaoArquivo).filter_by(publicacao_id=pub_id, vigente=True).first()


def _resumo(db: Session, p: m.Publicacao) -> dict:
    v = _vigente(db, p.id)
    paginas = db.query(func.count(m.Pagina.id)).filter_by(versao_id=v.id).scalar() if v else 0
    eixos = db.query(m.ClassificacaoEixo, m.EixoTematico).join(
        m.EixoTematico, m.EixoTematico.id == m.ClassificacaoEixo.eixo_id).filter(
        m.ClassificacaoEixo.publicacao_id == p.id,
        m.ClassificacaoEixo.situacao != "rejeitada").all()
    cats = db.query(m.CategoriaFonte).join(
        m.PublicacaoCategoria, m.PublicacaoCategoria.categoria_id == m.CategoriaFonte.id).filter(
        m.PublicacaoCategoria.publicacao_id == p.id).all()
    return {"id": p.id, "titulo": p.titulo, "tipo": _nome(db.get(m.TipoDocumento, p.tipo_id)),
            "fonte": _nome(db.get(m.FonteEmissora, p.fonte_id)), "data_site": p.data_site,
            "data_obra": p.data_obra, "paginas": paginas,
            "vigente_versao": v.id if v else None, "vigente_versao_numero": v.numero if v else None,
            "edicao": p.edicao, "eh_edicao_atual": p.edicao_atual,
            "url_oficial": p.url_oficial, "data_conferencia_fonte": p.data_conferencia_fonte,
            "obra": {"id": p.obra_id, "nome": db.get(m.Obra, p.obra_id).titulo} if p.obra_id else None,
            "eixos": [{"id": e.id, "nome": e.nome, "origem": c.origem, "situacao": c.situacao}
                      for c, e in eixos],
            "categorias": [_nome(c) for c in cats]}


@router.get("/publicacoes")
def listar(q: str = Query("", max_length=200), eixo: int | None = None,
           categoria: int | None = None, tipo: int | None = None, fonte: int | None = None,
           db: Session = Depends(get_db)):
    c = db.query(m.Publicacao)
    if q.strip():
        c = c.filter(func.unaccent(m.Publicacao.titulo).ilike(func.unaccent(
            "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")))
    if eixo:  # só classificação confirmada é confiável (RF-N08)
        c = c.filter(m.Publicacao.id.in_(db.query(m.ClassificacaoEixo.publicacao_id).filter_by(
            eixo_id=eixo, situacao="confirmada")))
    if categoria:
        c = c.filter(m.Publicacao.id.in_(db.query(m.PublicacaoCategoria.publicacao_id).filter_by(
            categoria_id=categoria)))
    if tipo:
        c = c.filter(m.Publicacao.tipo_id == tipo)
    if fonte:
        c = c.filter(m.Publicacao.fonte_id == fonte)
    return [_resumo(db, p) for p in c.order_by(m.Publicacao.titulo)]


@router.get("/publicacoes/{pid}")
def ficha(pid: int, db: Session = Depends(get_db)):
    p = db.get(m.Publicacao, pid)
    if not p:
        raise HTTPException(404, "Publicação não encontrada.")
    r = _resumo(db, p)
    versoes = db.query(m.VersaoArquivo).filter_by(publicacao_id=pid).order_by(
        m.VersaoArquivo.numero.desc()).all()
    irmas = db.query(m.Publicacao).filter_by(obra_id=p.obra_id).order_by(m.Publicacao.edicao).all() \
        if p.obra_id else [p]
    v = _vigente(db, pid)
    leis = []
    if v:
        linhas = db.query(m.Lei, m.Pagina.numero_pdf).join(
            m.CitacaoLei, m.CitacaoLei.lei_id == m.Lei.id).join(
            m.Pagina, m.Pagina.id == m.CitacaoLei.pagina_id).filter(
            m.Pagina.versao_id == v.id).order_by(m.Lei.numero, m.Pagina.numero_pdf).all()
        por_lei: dict[int, dict] = {}
        for lei, pg in linhas:
            e = por_lei.setdefault(lei.id, {"numero": lei.numero, "ano": lei.ano, "paginas": [],
                                            "trazida": lei.ementa is not None})
            e["paginas"].append(pg)
        leis = list(por_lei.values())
    r.update({
        "versoes": [{"id": x.id, "numero": x.numero, "vigente": x.vigente,
                     "data_coleta": x.data_coleta, "hash": x.hash_sha256} for x in versoes],
        "edicoes": [{"publicacao_id": x.id, "titulo": x.titulo, "edicao": x.edicao,
                     "data_obra": x.data_obra, "atual": x.edicao_atual} for x in irmas],
        "leis_citadas": leis})
    return r


@router.get("/versoes/{vid}/pdf")
def pdf(vid: int, db: Session = Depends(get_db)):
    v = db.get(m.VersaoArquivo, vid)
    arquivo = VERSOES / Path(v.caminho).name if v else None  # só o nome: nunca sai da pasta
    if not arquivo or not arquivo.is_file():
        raise HTTPException(404, "Arquivo não encontrado.")
    return FileResponse(arquivo, filename=arquivo.name, media_type="application/pdf", content_disposition_type="inline",
                        headers={"Cache-Control": "private, max-age=3600"})


def _pagina(db: Session, vid: int, numero_pdf: int) -> tuple[m.Pagina, m.VersaoArquivo]:
    v = db.get(m.VersaoArquivo, vid)
    pg = db.query(m.Pagina).filter_by(versao_id=vid, numero_pdf=numero_pdf).first() if v else None
    if not pg:
        raise HTTPException(404, "Página não encontrada.")
    return pg, v


@router.get("/versoes/{vid}/paginas/{numero_pdf}")
def pagina(vid: int, numero_pdf: int, db: Session = Depends(get_db)):
    pg, v = _pagina(db, vid, numero_pdf)
    atual = _vigente(db, v.publicacao_id)
    return {"pagina_id": pg.id, "publicacao_id": v.publicacao_id, "numero_pdf": pg.numero_pdf,
            "numero_impresso": pg.numero_impresso, "vigente": pg.vigente,
            "versao_atual_id": atual.id if atual else None, "texto": pg.texto}


@router.get("/publicacoes/{pid}/citacao")
def citar(pid: int, pagina_pdf: int | None = None, db: Session = Depends(get_db)):
    p = db.get(m.Publicacao, pid)
    if not p:
        raise HTTPException(404, "Publicação não encontrada.")
    impressa = None
    v = _vigente(db, pid)
    if pagina_pdf and v:
        pg = db.query(m.Pagina).filter_by(versao_id=v.id, numero_pdf=pagina_pdf).first()
        impressa = pg.numero_impresso if pg else None
    return {"citacao": citacao.abnt(p, impressa, pagina_pdf)}


@router.get("/leis")
def leis(situacao: str | None = None, db: Session = Depends(get_db)):
    c = db.query(m.Lei)
    if situacao:
        c = c.filter(m.Lei.situacao_vigencia == situacao)
    cont = {lei_id: (pgs, pubs) for lei_id, pgs, pubs in db.query(
        m.CitacaoLei.lei_id, func.count(m.CitacaoLei.id),
        func.count(func.distinct(m.VersaoArquivo.publicacao_id))).join(
        m.Pagina, m.Pagina.id == m.CitacaoLei.pagina_id).join(
        m.VersaoArquivo, m.VersaoArquivo.id == m.Pagina.versao_id).group_by(
        m.CitacaoLei.lei_id)}
    return [{"numero": x.numero, "ano": x.ano, "ementa": x.ementa, "situacao": x.situacao_vigencia,
             "data_conferencia": x.data_conferencia, "publicacao_id": x.publicacao_id,
             "total_paginas": cont.get(x.id, (0, 0))[0],
             "total_publicacoes": cont.get(x.id, (0, 0))[1]}
            for x in c.order_by(m.Lei.numero)]


@router.get("/eixos")
def eixos(db: Session = Depends(get_db)):
    return [_nome(e) for e in db.query(m.EixoTematico).order_by(m.EixoTematico.nome)]
