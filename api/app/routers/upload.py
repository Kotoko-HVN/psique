import re
import threading
import time
from datetime import date
from pathlib import Path

import httpx
import pymupdf
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_db
from app.deps import require_perfil
from app.ingest import cli, extrair
from app.services import upload

router = APIRouter(prefix="/api/curadoria/upload",
                   dependencies=[Depends(require_perfil("curador", "admin"))])
MAX_BYTES = 40 * 1024 * 1024  # igual ao client_max_body_size do nginx
MAX_PAGINAS = 1500
_um_por_vez = threading.Lock()  # a api tem 512 MB e 1 CPU


class PublicarIn(BaseModel):
    titulo: str = Field(min_length=3, max_length=500)
    tipo_id: int
    fonte_id: int
    data_obra: str | None = Field(None, max_length=40)
    url_oficial: str | None = Field(None, max_length=500, pattern=r"^https?://")
    confirmar: bool = False


def _pendentes() -> Path:
    pasta = cli.VERSOES / "pendentes"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def _arquivo(sha: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise HTTPException(404, "Envio não encontrado.")
    caminho = _pendentes() / f"{sha}.pdf"
    if not caminho.is_file():
        raise HTTPException(404, "Envio expirado. Selecione o arquivo de novo.")
    return caminho


def _extrair(caminho: Path) -> list[str]:
    try:
        with pymupdf.open(caminho, filetype="pdf") as doc:
            if doc.needs_pass:
                raise HTTPException(422, "PDF protegido por senha.")
            if doc.page_count > MAX_PAGINAS:
                raise HTTPException(422, f"PDF com mais de {MAX_PAGINAS} páginas.")
        textos = extrair.paginas(caminho)
    except HTTPException:
        raise
    except Exception:  # arquivo corrompido: o pymupdf lança tipos variados
        raise HTTPException(422, "Não foi possível ler o PDF.")
    if not textos:
        raise HTTPException(422, "PDF sem páginas.")
    return textos


def _analisar(db: Session, conteudo: bytes) -> dict:
    with _um_por_vez:
        pasta = _pendentes()
        for velho in pasta.glob("*.pdf"):
            if time.time() - velho.stat().st_mtime > 86400:
                velho.unlink(missing_ok=True)
        sha = upload.sha256(conteudo)
        caminho = pasta / f"{sha}.pdf"
        caminho.write_bytes(conteudo)
        try:
            return upload.analisar(db, sha, _extrair(caminho))
        except HTTPException:
            caminho.unlink(missing_ok=True)
            raise


@router.get("/opcoes")
def opcoes(db: Session = Depends(get_db)):
    return {k: [{"id": x.id, "nome": x.nome} for x in db.query(modelo).order_by(modelo.nome)]
            for k, modelo in (("tipos", m.TipoDocumento), ("fontes", m.FonteEmissora))}


@router.post("/analisar")
async def analisar(request: Request, db: Session = Depends(get_db)):
    # corpo cru (application/pdf): dispensa multipart e corta no limite enquanto lê
    conteudo = bytearray()
    async for parte in request.stream():
        conteudo += parte
        if len(conteudo) > MAX_BYTES:
            raise HTTPException(413, "Arquivo maior que 40 MB.")
    if not conteudo.startswith(b"%PDF-"):
        raise HTTPException(415, "O arquivo não é um PDF.")
    return await run_in_threadpool(_analisar, db, bytes(conteudo))


class TituloIn(BaseModel):
    titulo: str = Field(min_length=3, max_length=500)


@router.post("/{sha}/ia")
def conferir_ia(sha: str, d: TituloIn):
    amostra = "\n".join(t for t in _extrair(_arquivo(sha))[:8] if t.strip())
    if not amostra:
        return {"condiz": None, "titulo_detectado": None, "motivo": "PDF sem texto para conferir."}
    try:
        return upload.conferir_titulo(d.titulo, amostra)
    except httpx.HTTPError:
        raise HTTPException(503, "IA indisponível no momento. Confira o conteúdo manualmente.")


@router.post("/{sha}/publicar", status_code=201)
def publicar(sha: str, d: PublicarIn, db: Session = Depends(get_db)):
    if not db.get(m.TipoDocumento, d.tipo_id) or not db.get(m.FonteEmissora, d.fonte_id):
        raise HTTPException(422, "Tipo ou fonte inválidos.")
    with _um_por_vez:
        caminho = _arquivo(sha)
        if upload.sha256(caminho.read_bytes()) != sha:
            raise HTTPException(409, "Arquivo alterado. Envie de novo.")
        textos = _extrair(caminho)
        r = upload.analisar(db, sha, textos)  # o acervo pode ter mudado desde a análise
        if r["bloqueio"]:
            raise HTTPException(409, r["bloqueio"])
        if r["avisos"] and not d.confirmar:
            raise HTTPException(409, "Confirme os avisos antes de publicar.")
        pub = m.Publicacao(
            titulo=d.titulo.strip(), tipo_id=d.tipo_id, fonte_id=d.fonte_id,
            data_obra=d.data_obra or None, url_oficial=d.url_oficial or None,
            data_conferencia_fonte=date.today(), arquivo_origem=f"upload-{sha}.pdf")
        db.add(pub)
        try:
            db.flush()
            cli._gravar(db, pub, caminho, sha, textos)
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Este arquivo já está no acervo.")
        caminho.unlink(missing_ok=True)
    return {"publicacao_id": pub.id, "titulo": pub.titulo}
