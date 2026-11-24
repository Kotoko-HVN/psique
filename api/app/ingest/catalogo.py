from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml


@dataclass
class EntradaCatalogo:
    arquivo: str
    titulo: str
    tipo: str
    fonte: str
    url_oficial: str | None
    data_site: date | None
    data_obra: str | None
    categorias: list[str]
    obra: str | None
    edicao: int
    conferir: bool = False


def carregar(caminho: Path) -> list[EntradaCatalogo]:
    itens = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    return [EntradaCatalogo(
        arquivo=i["arquivo"], titulo=i["titulo"], tipo=i["tipo"], fonte=i["fonte"],
        url_oficial=i.get("url_oficial"), data_site=i.get("data_site"),
        data_obra=str(i["data_obra"]) if i.get("data_obra") else None,
        categorias=i.get("categorias") or [], obra=i.get("obra"),
        edicao=i.get("edicao") or 1, conferir=bool(i.get("conferir"))) for i in itens]
