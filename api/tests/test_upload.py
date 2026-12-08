import json

import httpx
import pymupdf
import pytest

from app import models as m
from app.ingest import cli
from app.services import upload
from tests.conftest import login

BASE = "/api/curadoria/upload"
TEXTO = [f"palavra{i} atenção psicossocial no território e cuidado em rede número {i}" for i in range(60)]


def pdf(linhas: list[str]) -> bytes:
    doc = pymupdf.open()
    doc.new_page().insert_text((40, 40), "\n".join(linhas), fontsize=8)
    return doc.tobytes()


@pytest.fixture(autouse=True)
def versoes(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "VERSOES", tmp_path)
    return tmp_path


@pytest.fixture
def curador(client, fabrica, db):
    login(client, fabrica.usuario("curador"))
    tipo = fabrica._obter(m.TipoDocumento, nome="referência técnica")
    fonte = fabrica._obter(m.FonteEmissora, nome="CREPOP/CFP")
    return {"titulo": "Cuidado em rede", "tipo_id": tipo.id, "fonte_id": fonte.id}


def analisar(client, conteudo):
    return client.post(f"{BASE}/analisar", content=conteudo,
                       headers={"Content-Type": "application/pdf"})


def test_so_curador_envia(client, fabrica):
    login(client, fabrica.usuario("estudante"))
    assert analisar(client, pdf(TEXTO)).status_code == 403


def test_recusa_o_que_nao_e_pdf(client, curador):
    assert analisar(client, b"<html>").status_code == 415
    assert analisar(client, b"%PDF-quebrado").status_code == 422


def test_publica_e_depois_bloqueia_duplicado(client, curador, db, versoes):
    original = pdf(TEXTO)
    r = analisar(client, original).json()
    assert r["bloqueio"] is None and r["avisos"] == []
    p = client.post(f"{BASE}/{r['sha']}/publicar", json=curador)
    assert p.status_code == 201, p.text
    assert db.query(m.Pagina).join(m.VersaoArquivo).filter(
        m.VersaoArquivo.publicacao_id == p.json()["publicacao_id"]).count() == 1
    assert (versoes / f"{r['sha']}.pdf").is_file()

    # mesmo arquivo
    assert "já está no acervo" in analisar(client, original).json()["bloqueio"]
    # outro arquivo, mesmo texto
    copia = analisar(client, pdf(TEXTO + ["fim"])).json()
    assert copia["sha"] != r["sha"] and "praticamente igual" in copia["bloqueio"]
    assert client.post(f"{BASE}/{copia['sha']}/publicar",
                       json={**curador, "confirmar": True}).status_code == 409


def test_parcialmente_igual_exige_confirmacao(client, curador):
    r = analisar(client, pdf(TEXTO)).json()
    client.post(f"{BASE}/{r['sha']}/publicar", json=curador)
    meio = analisar(client, pdf(TEXTO[:40] + [f"inédito{i} outro assunto bem diferente aqui {i}"
                                              for i in range(20)])).json()
    assert meio["bloqueio"] is None and meio["avisos"]
    assert client.post(f"{BASE}/{meio['sha']}/publicar", json=curador).status_code == 409
    assert client.post(f"{BASE}/{meio['sha']}/publicar",
                       json={**curador, "confirmar": True}).status_code == 201


def test_ia_alerta_e_tolera_resposta_ruim(client, curador, monkeypatch):
    sha = analisar(client, pdf(TEXTO)).json()["sha"]
    respostas = iter([json.dumps({"titulo": "Políticas de esporte"}),
                      "não é json", json.dumps({"titulo": 7})])

    def falso(url, **kw):
        assert "Atendimento no CAPS" not in kw["json"]["prompt"]  # a IA não vê o título digitado
        return httpx.Response(200, json={"response": next(respostas)},
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "post", falso)
    corpo = {"titulo": "Atendimento no CAPS"}
    assert client.post(f"{BASE}/{sha}/ia", json=corpo).json()["condiz"] is False
    assert client.post(f"{BASE}/{sha}/ia", json=corpo).json()["condiz"] is None
    assert client.post(f"{BASE}/{sha}/ia", json=corpo).json()["condiz"] is None
    assert client.post(f"{BASE}/{'0' * 64}/ia", json=corpo).status_code == 404


def test_trechos_ignora_acento_e_caixa():
    assert upload.trechos(["A Atenção à Saúde é um direito"]) == upload.trechos(
        ["a atencao a saude e um direito"])


def test_titulos_batem_pelas_palavras_distintivas():
    base = "Referências técnicas para atuação de psicólogas(os) "
    assert upload.titulos_batem(base + "no CAPS", base + "no Centro de Atenção Psicossocial (CAPS)")
    assert upload.titulos_batem(base + "em políticas de esporte", base + "no CAPS") is False
    assert upload.titulos_batem(base, base) is None
