from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.routers import admin, auth, busca, publicacoes

dev = settings.ambiente != "producao"
app = FastAPI(title="Psique", docs_url="/api/docs" if dev else None, redoc_url=None,
              openapi_url="/api/openapi.json" if dev else None)


@app.middleware("http")
async def csrf(request: Request, call_next):
    # cabeçalho customizado não é enviado por formulário de outro site
    if request.method not in ("GET", "HEAD", "OPTIONS") and \
            request.headers.get("x-requested-with") != "psique":
        return JSONResponse({"detail": "Cabeçalho CSRF ausente."}, status_code=403)
    return await call_next(request)


app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(busca.router)
app.include_router(publicacoes.router)


@app.get("/api/saude")
def saude():
    return {"ok": True}
