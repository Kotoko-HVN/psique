import pytest

from app import models as m
from app.routers import auth
from app.seguranca import criar_cookie, hash_senha, verificar_senha
from tests.conftest import login

CAD = {"nome": "Ana", "email": "ana@exemplo.org", "senha": "senha-longa-123",
       "perfil": "estudante", "municipio_id": None}


@pytest.fixture(autouse=True)
def _zera_limite():
    auth.tentativas.clear()
    auth.cadastros.clear()


@pytest.fixture
def cad(db):
    mun = m.Municipio(nome="Porto Alegre", codigo_ibge="9999990")
    db.add(mun)
    db.flush()
    return {**CAD, "municipio_id": mun.id}


def test_cadastro_e_login(client, db, cad):
    assert client.post("/api/auth/cadastro", json=cad).status_code == 201
    r = client.post("/api/auth/entrar", json={"email": "ANA@exemplo.org", "senha": CAD["senha"]})
    assert r.status_code == 200
    c = r.headers["set-cookie"]
    assert "HttpOnly" in c and "Secure" in c and "SameSite=lax" in c
    assert client.get("/api/auth/eu").json()["email"] == "ana@exemplo.org"
    assert client.post("/api/auth/cadastro", json=cad).status_code == 409
    assert client.post("/api/auth/cadastro", json={**cad, "email": "b@x.org",
                                                   "municipio_id": None}).status_code == 422


def test_cadastro_nao_aceita_curador(client, cad):
    assert client.post("/api/auth/cadastro", json={**cad, "perfil": "curador"}).status_code == 422
    assert client.post("/api/auth/cadastro", json={**cad, "senha": "curta"}).status_code == 422


def test_login_errado_401(client, fabrica):
    u = fabrica.usuario(senha_hash=hash_senha("certa-certa-1"))
    assert client.post("/api/auth/entrar", json={"email": u.email, "senha": "errada"}).status_code == 401
    assert client.post("/api/auth/entrar", json={"email": "x@y.org", "senha": "errada"}).status_code == 401


def test_rota_protegida_sem_cookie_401(client):
    assert client.get("/api/auth/eu").status_code == 401
    assert client.get("/api/admin/usuarios").status_code == 401


def test_estudante_nao_acessa_admin_403(client, fabrica):
    login(client, fabrica.usuario("estudante"))
    assert client.get("/api/admin/usuarios").status_code == 403


def test_post_sem_header_csrf_403(client, cad):
    r = client.post("/api/auth/cadastro", json=cad, headers={"X-Requested-With": ""})
    assert r.status_code == 403


def test_desativar_usuario_derruba_sessao(client, fabrica):
    adm, alvo = fabrica.usuario("admin"), fabrica.usuario("profissional")
    login(client, alvo)
    assert client.get("/api/auth/eu").status_code == 200
    login(client, adm)
    assert client.patch(f"/api/admin/usuarios/{alvo.id}", json={"ativo": False}).status_code == 200
    client.cookies.set("psique_sessao", criar_cookie(alvo.id, 1))  # cookie emitido antes
    assert client.get("/api/auth/eu").status_code == 401


def test_rate_limit_login(client, fabrica):
    u = fabrica.usuario(senha_hash=hash_senha("certa-certa-1"))
    codigos = [client.post("/api/auth/entrar", json={"email": u.email, "senha": "x"}).status_code
               for _ in range(11)]
    assert codigos[:10] == [401] * 10 and codigos[10] == 429


def test_municipios_e_hash(client, db):
    db.add(m.Municipio(nome="São Leopoldo", codigo_ibge="9999991"))
    db.flush()
    assert [x["nome"] for x in client.get("/api/municipios?q=sao leo").json()] == ["São Leopoldo"]
    assert verificar_senha(hash_senha("abc"), "abc") and not verificar_senha(hash_senha("abc"), "abd")


def test_sucesso_nao_zera_contador(client, fabrica):
    u = fabrica.usuario(senha_hash=hash_senha("certa-certa-1"))
    for _ in range(9):
        client.post("/api/auth/entrar", json={"email": u.email, "senha": "x"})
    assert client.post("/api/auth/entrar", json={"email": u.email, "senha": "certa-certa-1"}).status_code == 200
    assert client.post("/api/auth/entrar", json={"email": u.email, "senha": "x"}).status_code == 401
    assert client.post("/api/auth/entrar", json={"email": u.email, "senha": "x"}).status_code == 429


def test_troca_de_perfil_derruba_sessao_e_patch_vazio_nao(client, fabrica):
    adm, alvo = fabrica.usuario("admin"), fabrica.usuario("estudante")
    login(client, adm)
    assert client.patch(f"/api/admin/usuarios/{alvo.id}", json={}).status_code == 200
    assert alvo.versao_sessao == 1
    assert client.patch(f"/api/admin/usuarios/{alvo.id}", json={"perfil": "curador"}).status_code == 200
    assert alvo.versao_sessao == 2


def test_admin_nao_se_rebaixa_e_csrf_no_patch(client, fabrica):
    adm = fabrica.usuario("admin")
    login(client, adm)
    assert client.patch(f"/api/admin/usuarios/{adm.id}", json={"ativo": False}).status_code == 400
    r = client.patch(f"/api/admin/usuarios/{adm.id}", json={"ativo": True},
                     headers={"X-Requested-With": ""})
    assert r.status_code == 403


def test_cadastro_tem_rate_limit(client, cad):
    codigos = [client.post("/api/auth/cadastro", json={**cad, "email": f"x{i}@exemplo.org"}).status_code
               for i in range(6)]
    assert codigos == [201] * 5 + [429]


def test_sair_revoga_cookie(client, fabrica, db):
    u = fabrica.usuario()
    login(client, u)
    cookie = client.cookies.get("psique_sessao")
    assert client.post("/api/auth/sair").status_code == 200
    client.cookies.set("psique_sessao", cookie)
    assert client.get("/api/auth/eu").status_code == 401


def test_origem_diferente_403(client, fabrica):
    login(client, fabrica.usuario())
    assert client.post("/api/auth/sair", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/auth/sair", headers={"Origin": "https://testserver"}).status_code == 200
