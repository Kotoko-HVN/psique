from datetime import datetime, timedelta, timezone

from app import models as m
from tests.conftest import login


def _busca(db, usuario, termo, mun=None, **kw):
    db.add(m.RegistroConsulta(usuario_id=usuario.id if usuario else None, termo=termo,
                              perfil=usuario.perfil if usuario else "x", municipio_id=mun, **kw))
    db.flush()


def test_anonimiza_so_vencidos(client, fabrica, db):
    u = fabrica.usuario()
    _busca(db, u, "novo")
    _busca(db, u, "velho", prazo_guarda=datetime.now(timezone.utc) - timedelta(days=1))
    login(client, fabrica.usuario("encarregado"))
    assert client.post("/api/privacidade/anonimizar-vencidos").json() == {"anonimizados": 1}
    velho = db.query(m.RegistroConsulta).filter_by(termo="velho").one()
    novo = db.query(m.RegistroConsulta).filter_by(termo="novo").one()
    db.refresh(velho)
    assert velho.anonimizado and velho.usuario_id is None and velho.criado_em.hour == 0
    assert velho.prazo_guarda.hour == 0 and velho.prazo_guarda.minute == 0
    assert not novo.anonimizado and novo.usuario_id == u.id


def test_painel_k_anonimato(client, fabrica, db):
    grande = m.Municipio(nome="Cidade Grande", codigo_ibge="9999991")
    pequeno = m.Municipio(nome="Cidade Pequena", codigo_ibge="9999992")
    db.add_all([grande, pequeno])
    db.flush()
    for _ in range(5):
        _busca(db, fabrica.usuario(), "a", mun=grande.id)
    for _ in range(2):
        _busca(db, fabrica.usuario(), "b", mun=pequeno.id)
    login(client, fabrica.usuario("gestor"))
    r = client.get("/api/painel/uso?dias=30").json()
    nomes = {x["municipio"]: x["total"] for x in r["por_municipio"]}
    assert nomes["Cidade Grande"] == 5 and nomes["Outros"] == 2 and "Cidade Pequena" not in nomes
    assert "usuario_id" not in str(r)


def test_termo_de_um_usuario_nao_aparece_no_top(client, fabrica, db):
    sozinho, outros = fabrica.usuario(), [fabrica.usuario() for _ in range(3)]
    for _ in range(10):
        _busca(db, sozinho, "segredo")
    for u in outros:
        _busca(db, u, "caps")
    login(client, fabrica.usuario("gestor"))
    termos = [t["termo"] for t in client.get("/api/painel/uso").json()["termos_top"]]
    assert "caps" in termos and "segredo" not in termos


def test_gestor_nao_ve_bruto_403(client, fabrica):
    login(client, fabrica.usuario("gestor"))
    assert client.get("/api/privacidade/consultas").status_code == 403
    assert client.get("/api/privacidade/acessos").status_code == 403


def test_acesso_ao_bruto_fica_logado(client, fabrica, db):
    enc = fabrica.usuario("encarregado")
    _busca(db, fabrica.usuario(), "x")
    login(client, enc)
    r = client.get("/api/privacidade/consultas?pagina=1").json()
    assert r["total"] >= 1 and r["itens"][0]["usuario_email"]
    a = client.get("/api/privacidade/acessos").json()
    assert a[0]["usuario_email"] == enc.email and "registro_consulta" in a[0]["recurso"]


def test_painel_perfil_com_poucos_usuarios_vira_outros(client, fabrica, db):
    for _ in range(5):
        _busca(db, fabrica.usuario("estudante"), "a")
    _busca(db, fabrica.usuario("curador"), "b")
    login(client, fabrica.usuario("gestor"))
    perfis = {x["perfil"]: x["total"] for x in client.get("/api/painel/uso").json()["por_perfil"]}
    assert perfis["estudante"] == 5 and "curador" not in perfis and perfis["Outros"] >= 1
