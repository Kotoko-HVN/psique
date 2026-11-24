import hashlib
from datetime import date
from itertools import count

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app import models as m
from app.config import settings
from app.db import get_db
from app.main import app
from app.seguranca import criar_cookie

_n = count(1)


def _url_teste(url: str) -> str:
    return make_url(url).set(database="psique_test").render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def url_owner():
    return _url_teste(settings.database_url_owner)


@pytest.fixture(scope="session")
def url_app():
    return _url_teste(settings.database_url)


@pytest.fixture(scope="session")
def engine(url_owner):
    """Recria o schema de psique_test rodando a migração real, uma vez por sessão."""
    eng = create_engine(url_owner)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", url_owner.replace("%", "%%"))
    command.upgrade(cfg, "head")
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine):
    """Sessão dentro de uma transação que é revertida no fim; commit() vira savepoint."""
    conn = engine.connect()
    trans = conn.begin()
    sessao = Session(conn, join_transaction_mode="create_savepoint")
    yield sessao
    sessao.close()
    trans.rollback()
    conn.close()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app, base_url="https://testserver", headers={"X-Requested-With": "psique"})
    app.dependency_overrides.clear()


class Fabrica:
    def __init__(self, db):
        self.db = db

    def _obter(self, modelo, **chave):
        obj = self.db.query(modelo).filter_by(**chave).first()
        if not obj:
            obj = modelo(**chave)
            self.db.add(obj)
            self.db.flush()
        return obj

    def obra(self, titulo="Obra"):
        o = m.Obra(titulo=titulo)
        self.db.add(o)
        self.db.flush()
        return o

    def publicacao(self, titulo=None, **kw):
        i = next(_n)
        kw.setdefault("tipo_id", self._obter(m.TipoDocumento, nome="referência técnica").id)
        kw.setdefault("fonte_id", self._obter(m.FonteEmissora, nome="CREPOP/CFP").id)
        kw.setdefault("data_conferencia_fonte", date(2026, 11, 24))
        kw.setdefault("arquivo_origem", f"pub{i}.pdf")
        p = m.Publicacao(titulo=titulo or f"Publicação {i}", **kw)
        self.db.add(p)
        self.db.flush()
        return p

    def versao(self, publicacao, vigente=True, **kw):
        i = next(_n)
        kw.setdefault("hash_sha256", hashlib.sha256(str(i).encode()).hexdigest())
        kw.setdefault("caminho", f"v{i}.pdf")
        kw.setdefault("tamanho_bytes", 1000)
        kw.setdefault("numero", (self.db.query(func.max(m.VersaoArquivo.numero))
                                 .filter_by(publicacao_id=publicacao.id).scalar() or 0) + 1)
        v = m.VersaoArquivo(publicacao_id=publicacao.id, vigente=vigente, **kw)
        self.db.add(v)
        self.db.flush()
        return v

    def pagina(self, versao, texto="texto", numero_pdf=None, **kw):
        pg = m.Pagina(versao_id=versao.id, texto=texto, vigente=versao.vigente,
                      numero_pdf=numero_pdf or next(_n), **kw)
        self.db.add(pg)
        self.db.flush()
        return pg

    def usuario(self, perfil="profissional", **kw):
        i = next(_n)
        kw.setdefault("nome", f"Usuário {i}")
        kw.setdefault("email", f"u{i}@exemplo.org")
        kw.setdefault("senha_hash", "!")
        u = m.Usuario(perfil=perfil, **kw)
        self.db.add(u)
        self.db.flush()
        return u


@pytest.fixture
def fabrica(db):
    return Fabrica(db)


def login(client, usuario):
    """Cookie de sessão válido, sem passar pelo rate limit do login."""
    client.cookies.set("psique_sessao", criar_cookie(usuario.id, usuario.versao_sessao))
    return client
