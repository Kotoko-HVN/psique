from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import jobs
from app.config import settings
from app.routers import (admin, auth, busca, conta, curadoria, listas, painel, privacidade,
                         publicacoes,
                         upload)

dev = settings.ambiente != "producao"


@asynccontextmanager
async def lifespan(app: FastAPI):
    sch = jobs.iniciar(app)
    yield
    sch.shutdown(wait=False)


app = FastAPI(title="Psique", docs_url="/api/docs" if dev else None, redoc_url=None,
              openapi_url="/api/openapi.json" if dev else None, lifespan=lifespan)


@app.middleware("http")
async def csrf(request: Request, call_next):
    # cabeçalho customizado não é enviado por formulário de outro site
    if request.method not in ("GET", "HEAD", "OPTIONS") and \
            request.headers.get("x-requested-with") != "psique":
        return JSONResponse({"detail": "Cabeçalho CSRF ausente."}, status_code=403)
    origem = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origem and             urlsplit(origem).netloc != request.headers.get("host"):
        return JSONResponse({"detail": "Origem não permitida."}, status_code=403)
    return await call_next(request)


app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(busca.router)
app.include_router(publicacoes.router)
app.include_router(listas.router)
app.include_router(conta.router)
app.include_router(curadoria.router)
app.include_router(painel.router)
app.include_router(privacidade.router)
app.include_router(upload.router)


@app.get("/api/saude")
def saude():
    return {"ok": True}
