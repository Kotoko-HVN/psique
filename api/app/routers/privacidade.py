from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import require_perfil
from app.services import lgpd

router = APIRouter(prefix="/api/privacidade")
encarregado = require_perfil("encarregado")
POR_PAGINA = 50


@router.get("/consultas")
def consultas(pagina: int = Query(1, ge=1), db: Session = Depends(get_db),
              u: m.Usuario = Depends(encarregado)):
    # o acesso ao dado bruto fica registrado antes de devolvê-lo
    db.add(m.LogAcessoDados(usuario_id=u.id, acao="consulta_bruto",
                            recurso=f"registro_consulta?pagina={pagina}"))
    db.commit()
    q = db.query(m.RegistroConsulta, m.Usuario.email).outerjoin(
        m.Usuario, m.Usuario.id == m.RegistroConsulta.usuario_id).order_by(
        m.RegistroConsulta.id.desc()).offset((pagina - 1) * POR_PAGINA).limit(POR_PAGINA)
    return {"total": db.query(func.count(m.RegistroConsulta.id)).scalar(),
            "itens": [{"id": r.id, "usuario_id": r.usuario_id, "usuario_email": email,
                       "termo": r.termo, "criado_em": r.criado_em, "prazo_guarda": r.prazo_guarda,
                       "anonimizado": r.anonimizado} for r, email in q]}


@router.post("/anonimizar-vencidos")
def anonimizar(db: Session = Depends(get_db), _=Depends(encarregado)):
    return {"anonimizados": lgpd.anonimizar_vencidos(db)}


@router.get("/acessos")
def acessos(db: Session = Depends(get_db), _=Depends(encarregado)):
    q = db.query(m.LogAcessoDados, m.Usuario.email).join(
        m.Usuario, m.Usuario.id == m.LogAcessoDados.usuario_id).order_by(
        m.LogAcessoDados.id.desc()).limit(200)
    return [{"usuario_email": email, "recurso": a.recurso, "criado_em": a.criado_em}
            for a, email in q]
