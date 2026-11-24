import json

import httpx
import pytest

from app import models as m
from app.services import ia_eixos, leis_planalto
from tests.conftest import login


def test_estudante_nao_classifica_403(client, fabrica):
    login(client, fabrica.usuario("estudante"))
    assert client.post("/api/classificacoes", json={"publicacao_id": 1, "eixo_id": 1}).status_code == 403
    assert client.get("/api/curadoria/sugestoes").status_code == 403
    assert client.post("/api/eixos", json={"nome": "x"}).status_code == 403


def test_confirmar_sugestao_registra_revisor(client, fabrica, db):
    cur = fabrica.usuario("curador")
    eixo = m.EixoTematico(nome="Eixo teste")
    db.add(eixo)
    db.flush()
    pub = fabrica.publicacao("Doc")
    c = m.ClassificacaoEixo(publicacao_id=pub.id, eixo_id=eixo.id, origem="ia", situacao="sugerida")
    db.add(c)
    db.flush()
    login(client, cur)
    s = client.get("/api/curadoria/sugestoes").json()
    assert s[0]["titulo"] == "Doc" and s[0]["eixo"]["nome"] == "Eixo teste" and s[0]["criado_em"]
    assert client.post(f"/api/classificacoes/{c.id}/confirmar").json()["situacao"] == "confirmada"
    db.refresh(c)
    assert c.revisado_por == cur.id and c.revisado_em is not None
    assert client.get("/api/curadoria/sugestoes").json() == []


def test_ia_descarta_ids_invalidos(monkeypatch):
    def falso_post(url, **kw):
        assert kw["json"]["format"] == "json" and kw["json"]["options"]["temperature"] == 0
        return httpx.Response(200, json={"response": json.dumps({"eixos": [2, 99, "x", 2, 3, 1, True]})},
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "post", falso_post)
    eixos = [{"id": i, "nome": f"e{i}", "descricao": ""} for i in (1, 2, 3)]
    assert ia_eixos.sugerir("T", "texto", eixos) == [2, 3, 1]


def test_leis_pendentes_ordena_por_paginas(client, fabrica, db):
    login(client, fabrica.usuario("curador"))
    pg = [fabrica.pagina(fabrica.versao(fabrica.publicacao())) for _ in range(3)]
    pouca = m.Lei(numero=111, situacao_vigencia="não conferida")
    muita = m.Lei(numero=222, situacao_vigencia="não conferida")
    db.add_all([pouca, muita])
    db.flush()
    db.add(m.CitacaoLei(lei_id=pouca.id, pagina_id=pg[0].id))
    db.add_all(m.CitacaoLei(lei_id=muita.id, pagina_id=p.id) for p in pg)
    db.flush()
    r = client.get("/api/curadoria/leis-pendentes").json()
    assert [x["numero"] for x in r][:2] == [222, 111] and r[0]["total_paginas"] == 3
    assert client.patch("/api/leis/222", json={"situacao": "revogada", "data_conferencia": "2026-01-02"}
                        ).status_code == 200
    assert client.patch("/api/leis/222", json={"situacao": "xyz", "data_conferencia": "2026-01-02"}
                        ).status_code == 422


def test_trazer_lei_liga_publicacao(db):
    html = ("<html><body><h1>LEI Nº 10.216, DE 6 DE ABRIL DE 2001.</h1>"
            "<p>Dispõe sobre a proteção das pessoas.</p><p>" + "Art. 1º texto. " * 400 + "</p></body></html>")
    pub = leis_planalto.trazer(db, 10216, html.encode())
    lei = db.query(m.Lei).filter_by(numero=10216).one()
    assert lei.publicacao_id == pub.id and lei.situacao_vigencia == "em vigor" and lei.ano == 2001
    assert lei.ementa.startswith("Dispõe")
    assert db.query(m.Pagina).join(m.VersaoArquivo).filter_by(publicacao_id=pub.id).count() >= 2
