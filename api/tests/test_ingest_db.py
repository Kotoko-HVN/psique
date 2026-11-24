from dataclasses import replace
from datetime import date

import pytest
from fpdf import FPDF

from app import models as m
from app.ingest.catalogo import EntradaCatalogo
from app.ingest import cli
from app.ingest.cli import ingerir

ENTRADA = EntradaCatalogo(
    arquivo="mini.pdf", titulo="Mini", tipo="referencia_tecnica", fonte="CFP/CREPOP",
    url_oficial=None, data_site=date(2022, 1, 1), data_obra="2022", categorias=["Saúde"],
    obra=None, edicao=1)


def gerar_pdf(caminho, paginas=("Conforme a Lei 10.216/2001, a atenção.", "", "Lei 10216 de novo")):
    pdf = FPDF()
    pdf.set_font("Helvetica", size=12)
    for t in paginas:
        pdf.add_page()
        if t:
            pdf.multi_cell(0, 10, t)
    pdf.output(str(caminho))


@pytest.fixture(autouse=True)
def _armazem(tmp_path_factory, monkeypatch):
    monkeypatch.setattr(cli, "VERSOES", tmp_path_factory.mktemp("versoes"))


def _rodar(db, pasta):
    return ingerir(db, pasta, [ENTRADA], processos=1)


def test_ingest_idempotente_e_paginas(db, tmp_path):
    gerar_pdf(tmp_path / "mini.pdf")
    assert _rodar(db, tmp_path)["novos"] == 1
    r = _rodar(db, tmp_path)
    assert (r["novos"], r["versoes"], r["pulados"]) == (0, 0, 1)
    assert db.query(m.VersaoArquivo).count() == 1
    pgs = db.query(m.Pagina).order_by(m.Pagina.numero_pdf).all()
    assert [p.texto == "" for p in pgs] == [False, True, False]  # página em branco ok
    assert db.query(m.CitacaoLei).count() == 2
    lei = db.query(m.Lei).filter_by(numero=10216).one()
    assert (lei.situacao_vigencia, lei.ano) == ("não conferida", None)


def test_ingest_nova_versao(db, tmp_path):
    gerar_pdf(tmp_path / "mini.pdf")
    _rodar(db, tmp_path)
    gerar_pdf(tmp_path / "mini.pdf", ("Outro texto",))
    assert _rodar(db, tmp_path)["versoes"] == 1
    vs = db.query(m.VersaoArquivo).order_by(m.VersaoArquivo.id).all()
    assert [v.vigente for v in vs] == [False, True]
    assert [v.numero for v in vs] == [1, 2]
    assert db.query(m.Pagina).filter_by(versao_id=vs[0].id).count() == 3  # antiga consultável
    assert db.query(m.Pagina).filter_by(vigente=True).count() == 1
    assert db.query(m.Publicacao).count() == 1


def test_ingest_falha_isolada(db, tmp_path):
    gerar_pdf(tmp_path / "mini.pdf")
    (tmp_path / "ruim.pdf").write_bytes(b"isto nao e um pdf")
    ruim = replace(ENTRADA, arquivo="ruim.pdf", titulo="Ruim")
    r = ingerir(db, tmp_path, [ENTRADA, ruim], processos=1)
    assert r["novos"] == 1 and len(r["falhas"]) == 1 and "ruim.pdf" in r["falhas"][0]
    assert db.query(m.Publicacao).filter_by(arquivo_origem="mini.pdf").count() == 1
    assert db.query(m.Publicacao).filter_by(arquivo_origem="ruim.pdf").count() == 0


def test_mesmo_nome_cada_versao_serve_seus_bytes(db, tmp_path, client, fabrica, monkeypatch):
    from app.routers import publicacoes
    from tests.conftest import login
    monkeypatch.setattr(publicacoes, "VERSOES", cli.VERSOES)
    gerar_pdf(tmp_path / "mini.pdf", ("Primeira",))
    primeiro = (tmp_path / "mini.pdf").read_bytes()
    _rodar(db, tmp_path)
    gerar_pdf(tmp_path / "mini.pdf", ("Segunda",))
    segundo = (tmp_path / "mini.pdf").read_bytes()
    _rodar(db, tmp_path)
    v1, v2 = db.query(m.VersaoArquivo).order_by(m.VersaoArquivo.id).all()
    login(client, fabrica.usuario())
    assert client.get(f"/api/versoes/{v1.id}/pdf").content == primeiro
    assert client.get(f"/api/versoes/{v2.id}/pdf").content == segundo


def test_migrar_arquivos_idempotente(db, tmp_path):
    gerar_pdf(tmp_path / "mini.pdf")
    _rodar(db, tmp_path)
    v = db.query(m.VersaoArquivo).one()
    v.caminho = "mini.pdf"  # estado legado
    db.flush()
    assert cli.migrar_arquivos(db, tmp_path)["migrados"] == 1
    assert cli.migrar_arquivos(db, tmp_path) == {"migrados": 0, "ja_ok": 1, "falhas": []}
    assert v.caminho == f"{v.hash_sha256}.pdf" and (cli.VERSOES / v.caminho).is_file()
