import re
from collections import Counter

_NUM = re.compile(r"^[-–\s]*(\d{1,3})[-–\s]*$")
SUPORTE = 0.30


def _candidatos(texto: str) -> list[int]:
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]
    vistos = linhas[:3] + linhas[-3:]
    achados = [int(m.group(1)) for l in vistos if (m := _NUM.match(l))]
    return sorted({n for n in achados if 1 <= n <= 999})


def _moda(votos: list[int], minimo: float) -> int | None:
    if not votos:
        return None
    delta, n = Counter(votos).most_common(1)[0]
    return delta if n >= minimo else None


def numeros_impressos(textos: list[str]) -> list[str | None]:
    """Número impresso de cada página a partir do deslocamento dominante índice_pdf - número."""
    com_texto = sum(1 for t in textos if t.strip())
    cands = [_candidatos(t) for t in textos]
    minimo = SUPORTE * com_texto
    if not com_texto:
        return [None] * len(textos)

    # um voto por página e por delta
    delta = _moda([i - c for i, cs in enumerate(cands, 1) for c in cs], minimo)
    if delta is not None:
        return [str(i - delta) if i - delta >= 1 else None for i in range(1, len(textos) + 1)]

    # página dupla: dois candidatos consecutivos (2k, 2k+1) na mesma página
    duplas = [i - a // 2 for i, cs in enumerate(cands, 1) for a in cs if a % 2 == 0 and a + 1 in cs]
    d2 = _moda(duplas, minimo)
    if d2 is None:
        return [None] * len(textos)
    return [f"{2 * (i - d2)}–{2 * (i - d2) + 1}" if i - d2 >= 1 else None
            for i in range(1, len(textos) + 1)]
