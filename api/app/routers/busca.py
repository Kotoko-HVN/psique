from dataclasses import asdict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import usuario_atual
from app.services import busca

router = APIRouter(prefix="/api")


@router.get("/busca")
def buscar(q: str = Query("", max_length=300), pagina: int = Query(1, ge=1, le=500),
           eixo: int | None = None, categoria: int | None = None, tipo: int | None = None,
           fonte: int | None = None, anteriores: bool = False, registrar: bool = False,
           db: Session = Depends(get_db), u: m.Usuario = Depends(usuario_atual)):
    filtros = {"eixo": eixo, "categoria": categoria, "tipo": tipo, "fonte": fonte,
               "anteriores": anteriores}
    r = busca.buscar(db, q, pagina=pagina, eixo_id=eixo, categoria_id=categoria, tipo_id=tipo,
                     fonte_id=fonte, anteriores=anteriores)
    if q.strip() and registrar:  # só busca submetida (Enter / URL), não cada tecla
        db.add(m.RegistroConsulta(
            usuario_id=u.id, termo=q.strip(), filtros={k: v for k, v in filtros.items() if v},
            total_resultados=r.total, duracao_ms=r.tempo_ms, perfil=u.perfil,
            municipio_id=u.municipio_id))
        db.commit()
    return asdict(r)


@router.get("/sugestoes")
def sugestoes(q: str = Query("", max_length=100), db: Session = Depends(get_db),
              _: m.Usuario = Depends(usuario_atual)):
    return busca.sugerir(db, q)
