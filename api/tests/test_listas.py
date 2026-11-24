import pytest

from app import models as m
from app.services.filtro_texto import validar_nome_lista
from tests.conftest import login


@pytest.mark.parametrize("nome", ["CPF 123.456.789-00", "Lista 2024", "paciente João", "Sra. Maria",
                                  "a@b.com", "x" * 61, "  ", "Família de Ana"])
def test_nome_lista_bloqueia_cpf_e_paciente(nome):
    with pytest.raises(ValueError, match="LGPD"):
        validar_nome_lista(nome)


@pytest.mark.parametrize("nome", ["Leituras CAPS", "Lei 10.216", "Lei nº 8.069", "Portaria 3.088",
                                  "Resolução 01/2009"])
def test_nome_lista_ok(nome):
    assert validar_nome_lista(f" {nome} ") == nome


@pytest.mark.parametrize("nome", ["Lei 10.216 CPF 12345678900", "Portaria 3.088 tel 5199998888"])
def test_nome_lista_norma_com_cpf_bloqueia(nome):
    with pytest.raises(ValueError):
        validar_nome_lista(nome)


@pytest.fixture
def cenario(client, fabrica):
    u = fabrica.usuario()
    pub = fabrica.publicacao("Ref. técnica")
    pg = fabrica.pagina(fabrica.versao(pub), texto="0123456789" * 10)
    return login(client, u), u, pg


def test_trecho_fora_do_intervalo_422(cenario):
    c, _, pg = cenario
    lid = c.post("/api/listas", json={"nome": "Minha"}).json()["id"]
    for ini, fim in [(5, 5), (0, 101), (-1, 3), (0, 2001)]:
        r = c.post(f"/api/listas/{lid}/trechos", json={"pagina_id": pg.id, "inicio": ini, "fim": fim})
        assert r.status_code == 422
    r = c.post(f"/api/listas/{lid}/trechos", json={"pagina_id": pg.id, "inicio": 2, "fim": 8,
                                                    "etiqueta_id": 1})
    assert r.status_code == 201 and r.json()["texto"] == "234567"
    d = c.get(f"/api/listas/{lid}").json()
    assert d["trechos"][0]["titulo"] == "Ref. técnica" and d["trechos"][0]["etiqueta"]["id"] == 1
    assert c.delete(f"/api/trechos/{d['trechos'][0]['id']}").status_code == 204
    assert c.get("/api/etiquetas").json()[0]["nome"] == "citar"


def test_lista_de_outro_usuario_404(cenario, fabrica, client):
    c, _, pg = cenario
    lid = c.post("/api/listas", json={"nome": "Minha"}).json()["id"]
    login(client, fabrica.usuario())
    assert client.get(f"/api/listas/{lid}").status_code == 404
    assert client.patch(f"/api/listas/{lid}", json={"nome": "x"}).status_code == 404
    assert client.delete(f"/api/listas/{lid}").status_code == 404
    assert client.post(f"/api/listas/{lid}/trechos",
                       json={"pagina_id": pg.id, "inicio": 0, "fim": 3}).status_code == 404


def test_gestor_nao_cria_lista_403(client, fabrica):
    login(client, fabrica.usuario("gestor"))
    assert client.post("/api/listas", json={"nome": "x"}).status_code == 403


def test_apagar_meu_historico(client, fabrica, db):
    u, outro = fabrica.usuario(), fabrica.usuario()
    for x, t in [(u, "caps"), (outro, "creas")]:
        db.add(m.RegistroConsulta(usuario_id=x.id, termo=t))
    db.flush()
    c = login(client, u)
    assert [h["termo"] for h in c.get("/api/conta/historico").json()] == ["caps"]
    assert c.delete("/api/conta/historico").status_code == 204
    assert c.get("/api/conta/historico").json() == []
    assert db.query(m.RegistroConsulta).filter_by(usuario_id=outro.id).count() == 1
