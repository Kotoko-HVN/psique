"""Traz o texto de uma lei do Planalto para o acervo (RN-N06)."""
import hashlib
import re
from datetime import date
from html.parser import HTMLParser

import httpx
from sqlalchemy.orm import Session

from app import models as m

# só as leis com URL conhecida; ampliar a tabela quando houver outras
URLS = {10216: ("https://www.planalto.gov.br/ccivil_03/leis/leis_2001/l10216.htm", 2001)}
BLOCO = 3000
# o Planalto derruba clientes sem User-Agent de navegador
UA = {"User-Agent": "Mozilla/5.0 (compatible; Psique/1.0; +https://psique.kerlonr.com.br)"}


class _Texto(HTMLParser):
    def __init__(self):
        super().__init__()
        self.partes: list[str] = []
        self._pular = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._pular += 1
        elif tag in ("p", "br", "div", "tr", "li", "h1", "h2", "h3"):
            self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._pular -= 1

    def handle_data(self, data):
        if not self._pular:
            self.partes.append(data)


def html_para_texto(html: str) -> str:
    p = _Texto()
    p.feed(html)
    linhas = (re.sub(r"\s+", " ", x).strip() for x in "".join(p.partes).split("\n"))
    return "\n".join(x for x in linhas if x)


def blocos(texto: str, tam: int = BLOCO) -> list[str]:
    """Quebra em linhas inteiras, até ~tam caracteres por bloco."""
    saida, atual = [], ""
    for linha in texto.split("\n"):
        if atual and len(atual) + len(linha) + 1 > tam:
            saida.append(atual)
            atual = ""
        atual = f"{atual}\n{linha}" if atual else linha
    return saida + ([atual] if atual else [])


def _decodificar(conteudo: bytes) -> str:
    try:
        return conteudo.decode("utf-8")
    except UnicodeDecodeError:
        return conteudo.decode("cp1252", errors="replace")  # páginas antigas do Planalto


def trazer(db: Session, numero: int, conteudo: bytes | None = None) -> m.Publicacao:
    """`conteudo` permite injetar o HTML (testes); senão baixa do Planalto."""
    if numero not in URLS:
        raise ValueError(f"Sem URL cadastrada para a Lei {numero}.")
    url, ano = URLS[numero]
    if conteudo is None:
        r = httpx.get(url, timeout=30, follow_redirects=True, headers=UA)
        r.raise_for_status()
        conteudo = r.content
    texto = html_para_texto(_decodificar(conteudo))
    ementa = next((x for x in texto.split("\n") if x.lower().startswith("dispõe")), None)

    lei = db.query(m.Lei).filter_by(tipo_norma="Lei", numero=numero).order_by(m.Lei.id).first()
    if not lei:
        lei = m.Lei(numero=numero, tipo_norma="Lei")
        db.add(lei)
    lei.ano, lei.ementa = ano, ementa or lei.ementa
    lei.situacao_vigencia, lei.data_conferencia = "em vigor", date.today()
    if lei.publicacao_id:
        return db.get(m.Publicacao, lei.publicacao_id)

    def _obter(modelo, nome):
        o = db.query(modelo).filter_by(nome=nome).first()
        if not o:
            o = modelo(nome=nome)
            db.add(o)
            db.flush()
        return o

    pub = m.Publicacao(
        titulo=f"Lei nº {numero:,}/{ano}".replace(",", ".") + (f" - {ementa}" if ementa else ""),
        tipo_id=_obter(m.TipoDocumento, "lei").id,
        fonte_id=_obter(m.FonteEmissora, "Presidência da República").id,
        url_oficial=url, data_obra=str(ano), data_conferencia_fonte=date.today(),
        arquivo_origem=f"lei-{numero}")
    db.add(pub)
    db.flush()
    v = m.VersaoArquivo(publicacao_id=pub.id, numero=1, hash_sha256=hashlib.sha256(conteudo).hexdigest(),
                        caminho=url, tamanho_bytes=len(conteudo), vigente=True)
    db.add(v)
    db.flush()
    for i, b in enumerate(blocos(texto), 1):
        db.add(m.Pagina(versao_id=v.id, numero_pdf=i, numero_impresso=None, texto=b, vigente=True))
    lei.publicacao_id = pub.id
    db.flush()
    return pub
