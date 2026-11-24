from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import require_perfil
from app.services.filtro_texto import validar_nome_lista

router = APIRouter(prefix="/api")
dono = require_perfil("estudante", "profissional", "curador", "admin")


class NovaLista(BaseModel):
    nome: str


class NovoTrecho(BaseModel):
    pagina_id: int
    inicio: int
    fim: int
    etiqueta_id: int | None = None


def _nome(nome: str) -> str:
    try:
        return validar_nome_lista(nome)
    except ValueError as e:
        raise HTTPException(422, str(e))


def _lista(db: Session, lid: int, u: m.Usuario) -> m.ListaLeitura:
    lista = db.get(m.ListaLeitura, lid)
    if not lista or lista.usuario_id != u.id:
        raise HTTPException(404, "Lista não encontrada.")
    return lista


def _trecho(db: Session, t: m.TrechoSalvo) -> dict:
    pg = db.get(m.Pagina, t.pagina_id)
    v = db.get(m.VersaoArquivo, pg.versao_id)
    pub = db.get(m.Publicacao, v.publicacao_id)
    et = db.get(m.Etiqueta, t.etiqueta_id) if t.etiqueta_id else None
    return {"id": t.id, "pagina_id": pg.id, "versao_id": v.id, "publicacao_id": pub.id,
            "titulo": pub.titulo, "pagina_pdf": pg.numero_pdf, "pagina_impressa": pg.numero_impresso,
            "texto": pg.texto[t.inicio:t.fim],  # sempre do acervo, nunca texto do usuário
            "etiqueta": {"id": et.id, "nome": et.nome} if et else None}


@router.get("/listas")
def listar(db: Session = Depends(get_db), u: m.Usuario = Depends(dono)):
    return [{"id": x.id, "nome": x.nome} for x in
            db.query(m.ListaLeitura).filter_by(usuario_id=u.id).order_by(m.ListaLeitura.id)]


@router.post("/listas", status_code=201)
def criar(d: NovaLista, db: Session = Depends(get_db), u: m.Usuario = Depends(dono)):
    x = m.ListaLeitura(usuario_id=u.id, nome=_nome(d.nome))
    db.add(x)
    db.commit()
    return {"id": x.id, "nome": x.nome}


@router.get("/listas/{lid}")
def detalhe(lid: int, db: Session = Depends(get_db), u: m.Usuario = Depends(dono)):
    x = _lista(db, lid, u)
    ts = db.query(m.TrechoSalvo).filter_by(lista_id=x.id).order_by(m.TrechoSalvo.id)
    return {"id": x.id, "nome": x.nome, "trechos": [_trecho(db, t) for t in ts]}


@router.patch("/listas/{lid}")
def renomear(lid: int, d: NovaLista, db: Session = Depends(get_db), u: m.Usuario = Depends(dono)):
    x = _lista(db, lid, u)
    x.nome = _nome(d.nome)
    db.commit()
    return {"id": x.id, "nome": x.nome}


@router.delete("/listas/{lid}", status_code=204)
def apagar(lid: int, db: Session = Depends(get_db), u: m.Usuario = Depends(dono)):
    db.delete(_lista(db, lid, u))  # trechos saem por ON DELETE CASCADE
    db.commit()


@router.post("/listas/{lid}/trechos", status_code=201)
def salvar_trecho(lid: int, d: NovoTrecho, db: Session = Depends(get_db),
                  u: m.Usuario = Depends(dono)):
    x = _lista(db, lid, u)
    pg = db.get(m.Pagina, d.pagina_id)
    if not pg:
        raise HTTPException(404, "Página não encontrada.")
    if not (0 <= d.inicio < d.fim <= len(pg.texto)) or d.fim - d.inicio > 2000:
        raise HTTPException(422, "Trecho fora do intervalo da página (máximo de 2000 caracteres).")
    if d.etiqueta_id is not None and not db.get(m.Etiqueta, d.etiqueta_id):
        raise HTTPException(422, "Etiqueta inválida.")
    t = m.TrechoSalvo(lista_id=x.id, pagina_id=pg.id, inicio=d.inicio, fim=d.fim,
                      etiqueta_id=d.etiqueta_id)
    db.add(t)
    db.commit()
    return _trecho(db, t)


@router.delete("/trechos/{tid}", status_code=204)
def apagar_trecho(tid: int, db: Session = Depends(get_db), u: m.Usuario = Depends(dono)):
    t = db.get(m.TrechoSalvo, tid)
    if not t:
        raise HTTPException(404, "Trecho não encontrado.")
    _lista(db, t.lista_id, u)
    db.delete(t)
    db.commit()


@router.get("/etiquetas")
def etiquetas(db: Session = Depends(get_db), _: m.Usuario = Depends(dono)):
    return [{"id": e.id, "nome": e.nome} for e in db.query(m.Etiqueta).order_by(m.Etiqueta.id)]
