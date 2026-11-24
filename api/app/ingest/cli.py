"""CLI de carga: `python -m app.ingest.cli seed` e `python -m app.ingest.cli ingest <pasta>`."""
import argparse
import csv
import hashlib
import os
import shutil
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import yaml
from sqlalchemy import create_engine, func, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import models as m
from app.config import settings
from app.ingest import extrair, leis, paginacao
from app.ingest.catalogo import EntradaCatalogo, carregar

DADOS = Path(os.environ.get("DADOS_DIR", "/dados"))
PDFS = Path(os.environ.get("PDFS_DIR", "/pdfs"))
VERSOES = Path(os.environ.get("VERSOES_DIR", "/versoes"))  # cópia imutável por hash (RN-N02)
NOMES_TIPO = {"referencia_tecnica": "referência técnica", "gestores": "documento para gestores",
              "seminario": "seminário"}


def _obter(db: Session, modelo, **chave):
    obj = db.query(modelo).filter_by(**chave).first()
    if not obj:
        obj = modelo(**chave)
        db.add(obj)
        db.flush()
    return obj


def seed(db: Session, dados: Path = DADOS) -> None:
    from argon2 import PasswordHasher

    for e in carregar(dados / "catalogo.yaml"):
        _obter(db, m.FonteEmissora, nome=e.fonte)
        _obter(db, m.TipoDocumento, nome=NOMES_TIPO.get(e.tipo, e.tipo))
        for c in e.categorias:
            _obter(db, m.CategoriaFonte, nome=c)
    for eixo in yaml.safe_load((dados / "eixos.yaml").read_text(encoding="utf-8")):
        _obter(db, m.EixoTematico, nome=eixo["nome"]).descricao = eixo.get("descricao")
    with open(dados / "municipios_rs.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if not db.query(m.Municipio).filter_by(codigo_ibge=r["codigo_ibge"]).first():
                db.add(m.Municipio(codigo_ibge=r["codigo_ibge"], nome=r["nome"], uf=r["uf"]))
    email, senha = os.environ.get("ADMIN_EMAIL"), os.environ.get("ADMIN_SENHA")
    if email and senha and not db.query(m.Usuario).filter(
            text("lower(email) = lower(:e)").bindparams(e=email)).first():
        db.add(m.Usuario(nome="Administrador", email=email, perfil="admin",
                         senha_hash=PasswordHasher().hash(senha)))
    db.commit()


def _publicacao(db: Session, e: EntradaCatalogo, catalogo: list[EntradaCatalogo]) -> m.Publicacao:
    pub = db.query(m.Publicacao).filter_by(arquivo_origem=e.arquivo).first()
    if pub:
        return pub
    obra_id = None
    if e.obra:
        # sem coluna de slug: a obra é a das edições irmãs já ingeridas; senão nasce com o
        # título da edição mais antiga do catálogo
        irmas = sorted((x for x in catalogo if x.obra == e.obra), key=lambda x: x.edicao)
        existente = db.query(m.Publicacao.obra_id).filter(
            m.Publicacao.arquivo_origem.in_([x.arquivo for x in irmas]),
            m.Publicacao.obra_id.is_not(None)).first()
        if existente:
            obra_id = existente[0]
        else:
            obra = m.Obra(titulo=irmas[0].titulo)
            db.add(obra)
            db.flush()
            obra_id = obra.id
    pub = m.Publicacao(
        titulo=e.titulo, url_oficial=e.url_oficial, data_site=e.data_site, data_obra=e.data_obra,
        tipo_id=_obter(db, m.TipoDocumento, nome=NOMES_TIPO.get(e.tipo, e.tipo)).id,
        fonte_id=_obter(db, m.FonteEmissora, nome=e.fonte).id,
        data_conferencia_fonte=date.today(), obra_id=obra_id, edicao=e.edicao,
        arquivo_origem=e.arquivo)
    db.add(pub)
    db.flush()
    for c in e.categorias:
        db.add(m.PublicacaoCategoria(
            publicacao_id=pub.id, categoria_id=_obter(db, m.CategoriaFonte, nome=c).id))
    m.recalcular_edicao_atual(db, obra_id)
    return pub


def guardar(origem: Path, hash_: str) -> None:
    """Copia o PDF para `<sha256>.pdf`; mesmo nome de arquivo com conteúdo novo não sobrescreve."""
    VERSOES.mkdir(parents=True, exist_ok=True)
    destino = VERSOES / f"{hash_}.pdf"
    if not destino.exists():
        shutil.copy2(origem, destino)


def migrar_arquivos(db: Session, pasta: Path = PDFS) -> dict:
    """Move versões antigas (caminho = nome do PDF) para o armazém por hash. Idempotente."""
    res = {"migrados": 0, "ja_ok": 0, "falhas": []}
    for v in db.query(m.VersaoArquivo).order_by(m.VersaoArquivo.id):
        if v.caminho.startswith("http") or v.caminho == f"{v.hash_sha256}.pdf":  # lei do Planalto: sem PDF
            res["ja_ok"] += 1
            continue
        origem = pasta / Path(v.caminho).name
        if not origem.is_file() or hashlib.sha256(origem.read_bytes()).hexdigest() != v.hash_sha256:
            res["falhas"].append(f"versão {v.id}: {v.caminho} ausente ou com conteúdo diferente")
            continue
        guardar(origem, v.hash_sha256)
        v.caminho = f"{v.hash_sha256}.pdf"
        res["migrados"] += 1
    db.commit()
    return res


def _gravar(db: Session, pub: m.Publicacao, caminho: Path, hash_: str, textos: list[str]) -> bool:
    """Grava uma versão nova; devolve True se substituiu uma versão vigente anterior."""
    antiga = db.query(m.VersaoArquivo).filter_by(publicacao_id=pub.id, vigente=True).first()
    if antiga:
        antiga.vigente = False  # trigger propaga às páginas
        db.flush()
    maior = db.query(func.max(m.VersaoArquivo.numero)).filter_by(publicacao_id=pub.id).scalar()
    guardar(caminho, hash_)
    v = m.VersaoArquivo(publicacao_id=pub.id, numero=(maior or 0) + 1, hash_sha256=hash_, caminho=f"{hash_}.pdf",
                        tamanho_bytes=caminho.stat().st_size, vigente=True)
    db.add(v)
    db.flush()
    impressos = paginacao.numeros_impressos(textos)
    cur = db.connection().connection.cursor()  # psycopg, mesma transação da sessão
    with cur.copy("COPY pagina (versao_id, numero_pdf, numero_impresso, texto, vigente) "
                  "FROM STDIN") as cp:
        for i, (t, n) in enumerate(zip(textos, impressos), 1):
            cp.write_row((v.id, i, n, t, True))
    ids = dict(db.execute(text("SELECT numero_pdf, id FROM pagina WHERE versao_id = :v"),
                          {"v": v.id}).all())
    citacoes = [(i, n) for i, t in enumerate(textos, 1) for n in leis.citacoes(t)]
    if citacoes:
        # ano nulo = ainda não conferido; `trazer-lei` (Task 8) preenche
        numeros = sorted({n for _, n in citacoes})
        lei_id = dict(db.execute(text("SELECT numero, min(id) FROM lei WHERE tipo_norma = 'Lei' "
                                      "AND numero = ANY(:ns) GROUP BY numero"), {"ns": numeros}).all())
        for n in numeros:
            if n not in lei_id:
                lei_id[n] = db.execute(insert(m.Lei).returning(m.Lei.id), {
                    "numero": n, "ano": None, "situacao_vigencia": "não conferida"}).scalar_one()
        db.execute(insert(m.CitacaoLei).on_conflict_do_nothing(),
                   [{"lei_id": lei_id[n], "pagina_id": ids[i]} for i, n in citacoes])
    return antiga is not None


def ingerir(db: Session, pasta: Path, catalogo: list[EntradaCatalogo],
            processos: int = 4) -> dict:
    t0 = time.time()
    por_arquivo = {e.arquivo: e for e in catalogo}
    res = {"novos": 0, "versoes": 0, "pulados": 0, "sem_catalogo": [], "conferir": [], "falhas": []}
    pendentes = []  # (entrada, caminho, hash)
    for caminho in sorted(pasta.glob("*.pdf")):
        e = por_arquivo.get(caminho.name)
        if not e:
            res["sem_catalogo"].append(caminho.name)
            continue
        h = hashlib.sha256(caminho.read_bytes()).hexdigest()
        if db.query(m.VersaoArquivo).filter_by(hash_sha256=h).first():
            res["pulados"] += 1
        else:
            pendentes.append((e, caminho, h))
    if processos > 1 and len(pendentes) > 1:
        with ProcessPoolExecutor(processos) as ex:
            futuros = [ex.submit(extrair.paginas, c) for _, c, _ in pendentes]
    else:
        futuros = None
    for i, (e, caminho, h) in enumerate(pendentes):
        try:
            pgs = futuros[i].result() if futuros else extrair.paginas(caminho)
            nova_versao = _gravar(db, _publicacao(db, e, catalogo), caminho, h, pgs)
            db.commit()
        except Exception as exc:  # um PDF ruim não derruba o lote
            db.rollback()
            res["falhas"].append(f"{caminho.name}: {type(exc).__name__}: {exc}")
            continue
        res["versoes" if nova_versao else "novos"] += 1
        if e.conferir:
            res["conferir"].append(e.arquivo)
    res["tempo"] = time.time() - t0
    return res


def sugerir_eixos(db: Session) -> dict:
    """Pede à IA até 3 eixos por publicação sem classificação confirmada; grava como sugerida."""
    from app.services import ia_eixos

    eixos = [{"id": e.id, "nome": e.nome, "descricao": e.descricao}
             for e in db.query(m.EixoTematico).order_by(m.EixoTematico.id)]
    confirmadas = db.query(m.ClassificacaoEixo.publicacao_id).filter_by(situacao="confirmada")
    res = {"publicacoes": 0, "sugestoes": 0, "falhas": 0, "exemplo": None}
    for pub in db.query(m.Publicacao).filter(m.Publicacao.id.not_in(confirmadas)).order_by(
            m.Publicacao.id).all():
        textos = db.execute(text(
            "SELECT p.texto FROM pagina p JOIN versao_arquivo v ON v.id = p.versao_id "
            "WHERE v.publicacao_id = :p AND v.vigente AND length(btrim(p.texto)) > 0 "
            "ORDER BY p.numero_pdf LIMIT 8"), {"p": pub.id}).scalars().all()
        amostra = "\n".join(textos)[:2500]
        try:
            ids = ia_eixos.sugerir(pub.titulo, amostra, eixos)
        except Exception as exc:  # Ollama fora ou lento: segue para a próxima
            res["falhas"] += 1
            print(f"falha em {pub.id}: {type(exc).__name__}: {exc}", flush=True)
            continue
        res["publicacoes"] += 1
        for eid in ids:
            ins = insert(m.ClassificacaoEixo).on_conflict_do_nothing().values(
                publicacao_id=pub.id, eixo_id=eid, origem="ia", situacao="sugerida")
            if db.execute(ins).rowcount:
                res["sugestoes"] += 1
                res["exemplo"] = res["exemplo"] or f"{pub.titulo} -> eixo {eid}"
        db.commit()
        print(f"{pub.id} {pub.titulo[:60]} -> {ids}", flush=True)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m app.ingest.cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed")
    p = sub.add_parser("ingest")
    p.add_argument("pasta", type=Path)
    p.add_argument("--processos", type=int, default=4)
    sub.add_parser("migrar-arquivos")
    sub.add_parser("sugerir-eixos")
    pl = sub.add_parser("trazer-lei")
    pl.add_argument("numero", type=int)
    a = ap.parse_args()
    with Session(create_engine(settings.database_url_owner)) as db:
        if a.cmd == "seed":
            seed(db)
            print("seed ok")
        elif a.cmd == "migrar-arquivos":
            print(migrar_arquivos(db))
        elif a.cmd == "sugerir-eixos":
            print(sugerir_eixos(db))
        elif a.cmd == "trazer-lei":
            from app.services import leis_planalto
            pub = leis_planalto.trazer(db, a.numero)
            db.commit()
            print(f"publicação {pub.id}: {pub.titulo}")
        else:
            r = ingerir(db, a.pasta, carregar(DADOS / "catalogo.yaml"), min(a.processos, 4))
            print(f"{r['novos']} novos, {r['versoes']} versões, {r['pulados']} pulados, "
                  f"{r['tempo']:.1f}s")
            if r["sem_catalogo"]:
                print("sem entrada no catálogo:", ", ".join(r["sem_catalogo"]))
            if r["falhas"]:
                print(f"FALHAS ({len(r['falhas'])}):")
                print(*r["falhas"], sep="\n")
            if r["conferir"]:
                print(f"conferir=true ({len(r['conferir'])}):", ", ".join(r["conferir"]))
            if r["falhas"]:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
