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


def test_trocar_obra_recalcula_as_duas(client, fabrica, db):
    login(client, fabrica.usuario("curador"))
    a, b = fabrica.obra("A"), fabrica.obra("B")
    p1 = fabrica.publicacao(obra_id=a.id, edicao=1)
    p2 = fabrica.publicacao(obra_id=a.id, edicao=2)
    m.recalcular_edicao_atual(db, a.id)
    assert client.patch(f"/api/publicacoes/{p2.id}", json={"obra_id": b.id}).status_code == 200
    db.refresh(p1)
    db.refresh(p2)
    assert p1.edicao_atual and p2.edicao_atual


def test_revisar_so_sugerida_e_eixo_validacoes(client, fabrica, db):
    login(client, fabrica.usuario("curador"))
    e = m.EixoTematico(nome="Dup")
    db.add(e)
    db.flush()
    c = m.ClassificacaoEixo(publicacao_id=fabrica.publicacao().id, eixo_id=e.id, origem="ia",
                            situacao="confirmada")
    db.add(c)
    db.flush()
    assert client.post(f"/api/classificacoes/{c.id}/rejeitar").status_code == 409
    outro = client.post("/api/eixos", json={"nome": "Outro"}).json()["id"]
    assert client.patch(f"/api/eixos/{outro}", json={"nome": "  "}).status_code == 422
    assert client.patch(f"/api/eixos/{outro}", json={"nome": "Dup"}).status_code == 409


def test_patch_categorias_como_psique_app(engine, url_app, client):
    """O app (psique_app) precisa de DELETE em publicacao_categoria; o resto dos testes roda como owner."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.db import get_db
    from app.main import app
    from app.seguranca import criar_cookie
    from tests.conftest import Fabrica
    with Session(engine) as o:
        f = Fabrica(o)
        u = f.usuario("curador")
        cats = [m.CategoriaFonte(nome=f"cat-t{n}") for n in (1, 2)]
        o.add_all(cats)
        o.flush()
        pub = f.publicacao()
        o.add(m.PublicacaoCategoria(publicacao_id=pub.id, categoria_id=cats[0].id))
        o.commit()
        ids = (u.id, pub.id, [c.id for c in cats], u.versao_sessao)
    eng = create_engine(url_app)
    try:
        def sessao():
            with Session(eng) as s:
                yield s
        app.dependency_overrides[get_db] = sessao
        client.cookies.set("psique_sessao", criar_cookie(ids[0], ids[3]))
        r = client.patch(f"/api/publicacoes/{ids[1]}", json={"categorias": [ids[2][1]]})
        assert r.status_code == 200, r.text
    finally:
        app.dependency_overrides.clear()
        eng.dispose()
        with Session(engine) as o:
            o.query(m.PublicacaoCategoria).filter_by(publicacao_id=ids[1]).delete()
            o.query(m.Publicacao).filter_by(id=ids[1]).delete()
            o.query(m.CategoriaFonte).filter(m.CategoriaFonte.id.in_(ids[2])).delete()
            o.query(m.Usuario).filter_by(id=ids[0]).delete()
            o.commit()


def test_patch_parcial_preserva_url_oficial_e_lista_obras(client, fabrica, db):
    login(client, fabrica.usuario("curador"))
    obra = fabrica.obra("Manual")
    p = fabrica.publicacao("Doc", url_oficial="https://exemplo.gov.br/x", obra_id=obra.id, edicao=2)
    r = client.patch(f"/api/publicacoes/{p.id}", json={"data_conferencia_fonte": "2026-01-02"})
    assert r.status_code == 200
    db.refresh(p)
    assert p.url_oficial == "https://exemplo.gov.br/x" and str(p.data_conferencia_fonte) == "2026-01-02"
    ficha = client.get("/api/publicacoes").json()
    f = next(x for x in ficha if x["id"] == p.id)
    assert f["url_oficial"] and f["edicao"] == 2 and f["obra"] == {"id": obra.id, "nome": "Manual"}
    o = next(x for x in client.get("/api/obras").json() if x["id"] == obra.id)
    assert o["publicacoes"] == [{"id": p.id, "titulo": "Doc", "edicao": 2}]
    login(client, fabrica.usuario("estudante"))
    assert client.get("/api/obras").status_code == 403
