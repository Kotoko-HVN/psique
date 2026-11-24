from app.ingest import extrair, leis, paginacao


def test_paginacao_deslocamento():
    textos = [f"conteúdo\nlinha\nfim\n{i - 2}" if i >= 3 else "capa" for i in range(1, 11)]
    assert paginacao.numeros_impressos(textos) == [None, None] + [str(i) for i in range(1, 9)]


def test_paginacao_sem_numero():
    assert paginacao.numeros_impressos(["só texto"] * 5) == [None] * 5
    assert paginacao.numeros_impressos([""] * 5) == [None] * 5


def test_paginacao_dupla():
    textos = [f"x\n{2 * (i - 1)}\n{2 * (i - 1) + 1}" for i in range(1, 9)]
    assert paginacao.numeros_impressos(textos)[1:3] == ["2–3", "4–5"]


def test_leis_formatos():
    for f in ["Lei 10.216/2001", "Lei nº 10.216, de 6 de abril de 2001", "Lei n. 10216",
              "Lei Federal nº 10.216", "LEI No 10.216", "Lei\n10.216", "lei n° 10.216/01"]:
        assert leis.citacoes(f) == [10216], f
    assert leis.citacoes("Lei 8.080 e Lei 8.142; de novo Lei 8.080; Lei Complementar 101") == [8080, 8142]
    assert leis.citacoes("a lei 12 do jogo, ano 2001") == []


def test_extrair_repara_hifen():
    assert extrair.reparar("aten-\nção") == "atenção"
    assert extrair.reparar("pós-\nGraduação") == "pós-\nGraduação"
