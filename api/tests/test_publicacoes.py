from datetime import date

import pytest

from app import models as m
from app.routers import publicacoes
from app.services import citacao
from tests.conftest import login


@pytest.fixture
def logado(client, fabrica):
    return login(client, fabrica.usuario())


def test_pdf_sem_login_401(client):
    assert client.get("/api/versoes/1/pdf").status_code == 401
    assert client.get("/api/publicacoes").status_code == 401


def test_pdf_versao_antiga_acessivel(logado, fabrica, tmp_path, monkeypatch):
    monkeypatch.setattr(publicacoes, "VERSOES", tmp_path)
    (tmp_path / "velho.pdf").write_bytes(b"%PDF-1.4 velho")
    pub = fabrica.publicacao()
    antiga = fabrica.versao(pub, vigente=False, caminho="velho.pdf")
    r = logado.get(f"/api/versoes/{antiga.id}/pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert r.headers["content-disposition"].startswith("inline")
    assert "private" in r.headers["cache-control"]
    traversal = fabrica.versao(pub, vigente=False, caminho="../../etc/passwd")
    assert logado.get(f"/api/versoes/{traversal.id}/pdf").status_code == 404


def test_ficha_lista_edicoes_e_atual(logado, fabrica, db):
    obra = fabrica.obra("CAPS")
    p1 = fabrica.publicacao("CAPS 2013", obra_id=obra.id, edicao=1, data_obra="2013")
    p2 = fabrica.publicacao("CAPS 2022", obra_id=obra.id, edicao=2, data_obra="2022")
    m.recalcular_edicao_atual(db, obra.id)
    v = fabrica.versao(p2)
    pg = fabrica.pagina(v, "Lei 10.216", numero_pdf=3)
    lei = m.Lei(numero=10216, ano=None, situacao_vigencia="não conferida")
    db.add(lei)
    db.flush()
    db.add(m.CitacaoLei(lei_id=lei.id, pagina_id=pg.id))
    db.flush()
    f = logado.get(f"/api/publicacoes/{p2.id}").json()
    assert [(e["edicao"], e["atual"]) for e in f["edicoes"]] == [(1, False), (2, True)]
    assert f["eh_edicao_atual"] and f["versoes"][0]["numero"] == 1
    assert f["leis_citadas"] == [{"numero": 10216, "ano": None, "paginas": [3], "trazida": False}]
    lista = logado.get("/api/publicacoes").json()
    assert {x["titulo"] for x in lista} == {"CAPS 2013", "CAPS 2022"}
    assert lista[0]["tipo"]["nome"] and isinstance(lista[0]["categorias"], list)


def test_pagina_traz_texto_e_id(logado, fabrica):
    pub = fabrica.publicacao()
    v = fabrica.versao(pub)
    pg = fabrica.pagina(v, "conteúdo", numero_pdf=4, numero_impresso="2")
    r = logado.get(f"/api/versoes/{v.id}/paginas/4").json()
    assert r == {"pagina_id": pg.id, "publicacao_id": pub.id, "numero_pdf": 4,
                 "numero_impresso": "2", "vigente": True, "versao_atual_id": v.id,
                 "texto": "conteúdo"}
    assert logado.get(f"/api/versoes/{v.id}/paginas/99").status_code == 404


def test_citacao_usa_pagina_impressa(fabrica):
    pub = fabrica.publicacao("Título X", data_obra="2022", edicao=2, url_oficial="https://x.org/")
    s = citacao.abnt(pub, "50", 51, hoje=date(2026, 11, 24))
    assert s == ("CONSELHO FEDERAL DE PSICOLOGIA. **Título X**. 2. ed. Brasília: CFP, 2022. "
                 "p. 50. Disponível em: <https://x.org/>. Acesso em: 24 nov. 2026.")


def test_citacao_cai_para_pdf_sem_impressa(logado, fabrica):
    pub = fabrica.publicacao("Y", data_obra="2019")
    v = fabrica.versao(pub)
    fabrica.pagina(v, "t", numero_pdf=9)
    c = logado.get(f"/api/publicacoes/{pub.id}/citacao", params={"pagina_pdf": 9}).json()["citacao"]
    assert "p. 9." in c and "2. ed." not in c and "Brasília: CFP, 2019." in c


def test_leis_e_eixos(logado, db, fabrica):
    db.add(m.EixoTematico(nome="Eixo Z"))
    db.add(m.Lei(numero=8080, ano=1990, ementa="SUS", situacao_vigencia="vigente"))
    db.flush()
    assert any(e["nome"] == "Eixo Z" for e in logado.get("/api/eixos").json())
    r = logado.get("/api/leis", params={"situacao": "vigente"}).json()
    assert r[0]["numero"] == 8080 and r[0]["total_paginas"] == 0
