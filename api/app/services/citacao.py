import re
from datetime import date

from app import models as m

_MESES = ["jan.", "fev.", "mar.", "abr.", "maio", "jun.", "jul.", "ago.", "set.", "out.", "nov.",
          "dez."]


def data_abnt(d: date) -> str:
    return f"{d.day} {_MESES[d.month - 1]} {d.year}"


def _ano(pub: m.Publicacao) -> str | None:
    achado = re.search(r"\d{4}", pub.data_obra or "")
    return achado.group() if achado else (str(pub.data_site.year) if pub.data_site else None)


def abnt(pub: m.Publicacao, pagina_impressa: str | None, pagina_pdf: int | None,
         hoje: date | None = None) -> str:
    """Citação ABNT; usa a página impressa e só cai para a do PDF se ela não existir."""
    partes = ["CONSELHO FEDERAL DE PSICOLOGIA.", f"**{pub.titulo}**."]
    if pub.edicao and pub.edicao > 1:
        partes.append(f"{pub.edicao}. ed.")
    ano = _ano(pub)
    partes.append(f"Brasília: CFP, {ano}." if ano else "Brasília: CFP.")
    pagina = pagina_impressa or (str(pagina_pdf) if pagina_pdf else None)
    if pagina:
        partes.append(f"p. {pagina}.")
    if pub.url_oficial:
        partes.append(f"Disponível em: <{pub.url_oficial}>.")
    partes.append(f"Acesso em: {data_abnt(hoje or date.today())}.")
    return " ".join(partes)
