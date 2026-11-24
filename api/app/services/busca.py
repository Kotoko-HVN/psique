import html
import re
import time
from dataclasses import dataclass, field

from sqlalchemy import text
from sqlalchemy.orm import Session
from app.ingest.leis import _LEI

HEADLINE = "StartSel=\x01, StopSel=\x02, MaxFragments=2, MaxWords=30, MinWords=12"


@dataclass
class ResultadoBusca:
    total: int = 0
    tempo_ms: int = 0
    itens: list[dict] = field(default_factory=list)
    por_publicacao: list[dict] = field(default_factory=list)
    aviso: str | None = None


def _destacar(trecho: str) -> str:
    # escapa tudo e só então libera <mark>: é a única tag permitida
    return html.escape(trecho).replace("\x01", "<mark>").replace("\x02", "</mark>")


def _tsquery(q: str, params: dict) -> str | None:
    """Expressão SQL da tsquery. Números de lei viram (10.216 | 10216) e a palavra "lei" some."""
    numeros = [int(x.group(1).replace(".", "")) for x in _LEI.finditer(q)]
    resto = _LEI.sub(" ", q).strip()
    if not re.search(r"\w", resto):  # sobraram só aspas ou sinais
        resto = ""
    partes = []
    if resto:
        params["q"] = resto
        partes.append("websearch_to_tsquery('pt_unaccent', :q)")
    for i, n in enumerate(dict.fromkeys(numeros)):
        params[f"lei{i}"] = f"'{n:,}'".replace(",", ".") + f" | '{n}'"
        partes.append(f"to_tsquery('pt_unaccent', :lei{i})")
    return "(" + " && ".join(partes) + ")" if partes else None


def _condicoes(tsq, eixo_id, categoria_id, tipo_id, fonte_id, anteriores, params):
    c = ["p.busca @@ " + tsq]
    if not anteriores:
        c += ["p.vigente", "pub.edicao_atual"]
    if eixo_id:  # só classificação confirmada é confiável (RF-N08)
        c.append("EXISTS (SELECT 1 FROM classificacao_eixo ce WHERE ce.publicacao_id = pub.id "
                 "AND ce.eixo_id = :eixo AND ce.situacao = 'confirmada')")
        params["eixo"] = eixo_id
    if categoria_id:
        c.append("EXISTS (SELECT 1 FROM publicacao_categoria pc WHERE pc.publicacao_id = pub.id "
                 "AND pc.categoria_id = :cat)")
        params["cat"] = categoria_id
    if tipo_id:
        c.append("pub.tipo_id = :tipo")
        params["tipo"] = tipo_id
    if fonte_id:
        c.append("pub.fonte_id = :fonte")
        params["fonte"] = fonte_id
    return " AND ".join(c)


_JOIN = ("FROM pagina p JOIN versao_arquivo v ON v.id = p.versao_id "
         "JOIN publicacao pub ON pub.id = v.publicacao_id")


def buscar(db: Session, q: str, *, pagina=1, por_pagina=20, eixo_id=None, categoria_id=None,
           tipo_id=None, fonte_id=None, anteriores=False) -> ResultadoBusca:
    t0 = time.perf_counter()
    q = q.strip()
    params = {"lim": por_pagina, "off": (max(pagina, 1) - 1) * por_pagina, "hl": HEADLINE}
    TSQ = _tsquery(q, params) if q else None
    if not TSQ or db.execute(text(f"SELECT numnode({TSQ})"), params).scalar() == 0:
        return ResultadoBusca(aviso="Digite um termo de busca com palavras relevantes.")
    onde = _condicoes(TSQ, eixo_id, categoria_id, tipo_id, fonte_id, anteriores, params)

    grupos = db.execute(text(
        f"SELECT pub.id, pub.titulo, count(*) {_JOIN} WHERE {onde} "
        "GROUP BY pub.id, pub.titulo ORDER BY count(*) DESC, pub.titulo"), params).all()
    r = ResultadoBusca(
        total=sum(g[2] for g in grupos),
        por_publicacao=[{"publicacao_id": g[0], "titulo": g[1], "ocorrencias": g[2]}
                        for g in grupos])
    if r.total:
        linhas = db.execute(text(
            f"""WITH top AS (
                  SELECT p.id, p.numero_pdf, p.numero_impresso, p.texto, p.vigente,
                         v.id AS versao_id, v.numero AS versao_numero, pub.id AS pub_id,
                         pub.titulo, pub.edicao_atual, ts_rank_cd(p.busca, {TSQ}) AS rank
                  {_JOIN} WHERE {onde}
                  ORDER BY rank DESC, p.id LIMIT :lim OFFSET :off)
                SELECT id, pub_id, titulo, versao_id, versao_numero, vigente, edicao_atual,
                       numero_pdf, numero_impresso, rank,
                       ts_headline('pt_unaccent', texto, {TSQ}, :hl) AS trecho
                FROM top ORDER BY rank DESC, id"""), params).all()
        r.itens = [{"pagina_id": l.id, "publicacao_id": l.pub_id, "titulo": l.titulo,
                    "versao_id": l.versao_id, "versao_numero": l.versao_numero,
                    "vigente": l.vigente, "edicao_atual": l.edicao_atual,
                    "pagina_pdf": l.numero_pdf, "pagina_impressa": l.numero_impresso,
                    "trecho_html": _destacar(l.trecho), "rank": float(l.rank)} for l in linhas]
    r.tempo_ms = int((time.perf_counter() - t0) * 1000)
    return r


def sugerir(db: Session, q: str) -> list[dict]:
    q = q.strip()[:100]
    if not q:
        return []
    padrao = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    linhas = db.execute(text(
        "SELECT id, titulo FROM publicacao WHERE titulo ILIKE :p OR similarity(titulo, :q) > 0.2 "
        "ORDER BY similarity(titulo, :q) DESC, titulo LIMIT 8"), {"p": padrao, "q": q}).all()
    return [{"id": i, "titulo": t} for i, t in linhas]
