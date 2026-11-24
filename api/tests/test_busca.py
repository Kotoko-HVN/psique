import pytest

from app import models as m
from app.services.busca import buscar
from tests.conftest import login


@pytest.fixture
def acervo(fabrica):
    pub = fabrica.publicacao("Referências para CAPS")
    v = fabrica.versao(pub)
    fabrica.pagina(v, "O sigilo profissional é um dever. Acolhimento na rede.", numero_pdf=7,
                   numero_impresso="5")
    fabrica.pagina(v, "A Lei 10.216 trata da saúde mental. Outro assunto qualquer.", numero_pdf=8)
    return pub, v


def test_busca_retorna_pagina_e_trecho(db, acervo):
    r = buscar(db, "sigilo")
    i = r.itens[0]
    assert (r.total, i["pagina_pdf"], i["pagina_impressa"], i["versao_numero"]) == (1, 7, "5", 1)
    assert "<mark>sigilo</mark>" in i["trecho_html"]


def test_busca_acento_caixa(db, fabrica):
    v = fabrica.versao(fabrica.publicacao())
    fabrica.pagina(v, "A atenção ao TERRITÓRIO é central.")
    assert buscar(db, "atencao territorio").total == 1


def test_busca_frase_aspas(db, fabrica):
    v = fabrica.versao(fabrica.publicacao())
    fabrica.pagina(v, "escuta qualificada é importante", numero_pdf=1)
    fabrica.pagina(v, "qualificada escuta ao contrário", numero_pdf=2)
    assert buscar(db, '"escuta qualificada"').total == 1


@pytest.mark.parametrize("q", ["", "de", '"', "-", "   "])
def test_busca_vazia_ou_stopword(db, acervo, q):
    r = buscar(db, q)
    assert r.itens == [] and r.total == 0 and r.aviso


def test_busca_escapa_html(db, fabrica):
    v = fabrica.versao(fabrica.publicacao())
    fabrica.pagina(v, "o sigilo em saúde & educação exige cuidado com os dados das pessoas atendidas")
    t = buscar(db, "sigilo").itens[0]["trecho_html"]
    assert "&amp;" in t and "<mark>sigilo</mark>" in t and "& " not in t


def test_busca_so_vigente_por_padrao_e_anteriores(db, fabrica):
    pub = fabrica.publicacao()
    antiga = fabrica.versao(pub, vigente=False)
    fabrica.pagina(antiga, "sigilo antigo")
    nova = fabrica.versao(pub)
    fabrica.pagina(nova, "sigilo novo")
    assert [i["versao_id"] for i in buscar(db, "sigilo").itens] == [nova.id]
    assert buscar(db, "sigilo", anteriores=True).total == 2


def test_edicao_antiga_so_com_anteriores(db, fabrica):
    obra = fabrica.obra()
    p1 = fabrica.publicacao(obra_id=obra.id, edicao=1)
    p2 = fabrica.publicacao(obra_id=obra.id, edicao=2)
    m.recalcular_edicao_atual(db, obra.id)
    for p in (p1, p2):
        fabrica.pagina(fabrica.versao(p), "sigilo")
    assert [i["publicacao_id"] for i in buscar(db, "sigilo").itens] == [p2.id]
    assert buscar(db, "sigilo", anteriores=True).total == 2


def test_filtro_eixo_so_confirmada(db, fabrica):
    eixo = m.EixoTematico(nome="Eixo X")
    db.add(eixo)
    db.flush()
    a, b = fabrica.publicacao(), fabrica.publicacao()
    for p, sit in ((a, "confirmada"), (b, "sugerida")):
        fabrica.pagina(fabrica.versao(p), "sigilo")
        db.add(m.ClassificacaoEixo(publicacao_id=p.id, eixo_id=eixo.id, origem="ia", situacao=sit))
    db.flush()
    assert [i["publicacao_id"] for i in buscar(db, "sigilo", eixo_id=eixo.id).itens] == [a.id]


def test_busca_registra_consulta(client, db, fabrica, acervo):
    u = fabrica.usuario()
    login(client, u)
    client.get("/api/busca", params={"q": "sigilo"})  # digitando: não grava
    assert db.query(m.RegistroConsulta).filter_by(usuario_id=u.id).count() == 0
    r = client.get("/api/busca", params={"q": "sigilo", "registrar": 1})
    assert r.status_code == 200 and r.json()["total"] == 1
    reg = db.query(m.RegistroConsulta).filter_by(usuario_id=u.id).one()
    assert (reg.termo, reg.total_resultados, reg.perfil) == ("sigilo", 1, "profissional")
    assert client.get("/api/busca", params={"q": "x" * 301}).status_code == 422


def test_busca_exige_login_e_sugestoes(client, db, fabrica, acervo):
    assert client.get("/api/busca", params={"q": "sigilo"}).status_code == 401
    login(client, fabrica.usuario())
    assert client.get("/api/sugestoes", params={"q": "caps"}).json() == [
        {"id": acervo[0].id, "titulo": "Referências para CAPS"}]


@pytest.mark.parametrize("q", ["Lei 10.216", "lei 10216", '"Lei 10.216"', "Lei nº 10.216"])
def test_busca_por_numero_de_lei(db, fabrica, q):
    v = fabrica.versao(fabrica.publicacao())
    fabrica.pagina(v, "Conforme a Lei nº 10.216, de 6 de abril de 2001, o cuidado é territorial.",
                   numero_pdf=1)
    fabrica.pagina(v, "Esta página cita a lei 10216 sem pontuação.", numero_pdf=2)
    fabrica.pagina(v, "Outra lei qualquer, sem número relevante.", numero_pdf=3)
    assert buscar(db, q).total == 2


def test_busca_lei_com_outro_termo(db, fabrica):
    v = fabrica.versao(fabrica.publicacao())
    fabrica.pagina(v, "A Lei 10.216 e o território.", numero_pdf=1)
    fabrica.pagina(v, "A Lei 10.216 apenas.", numero_pdf=2)
    assert buscar(db, "Lei 10.216 território").total == 1
