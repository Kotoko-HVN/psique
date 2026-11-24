import re
from pathlib import Path

import pymupdf

# "aten-\nção" -> "atenção": só repara quando a linha seguinte continua em minúscula.
_HIFEN = re.compile(r"(\w)-\n([a-zà-ÿ])")


def reparar(texto: str) -> str:
    # NUL não cabe em coluna text do Postgres
    return _HIFEN.sub(r"\1\2", texto.replace("\x00", ""))


def paginas(caminho: Path) -> list[str]:
    """Texto por página; '' se a página não tem texto (PDF escaneado)."""
    with pymupdf.open(caminho) as doc:
        return [reparar(p.get_text()) for p in doc]
