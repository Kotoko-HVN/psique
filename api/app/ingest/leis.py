import re

# "Lei 10.216", "Lei nº 10.216/2001", "Lei n. 10216", "Lei Federal no 10.216", "LEI Nº 10.216"
_LEI = re.compile(
    r"\bLEI(?:\s+Federal)?\s+(?:N[º°o.]{0,2}\s*)?(\d{1,3}(?:\.\d{3})+|\d{3,6})(?!\d)",
    re.IGNORECASE)


def citacoes(texto: str) -> list[int]:
    """Números de lei citados na página, sem repetição, na ordem em que aparecem."""
    achados = (int(m.group(1).replace(".", "")) for m in _LEI.finditer(texto))
    return list(dict.fromkeys(achados))
