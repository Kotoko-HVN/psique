import re

_MSG = "Nome de lista não pode conter dados de pessoas atendidas (LGPD)."
_PESSOA = re.compile(r"\b(sr|sra|paciente|usuári[oa]|atendid[oa]|família de)\b", re.IGNORECASE)
_EMAIL = re.compile(r"\S+@\S+")
_DIGITOS = re.compile(r"(?:\d[\s.\-]?){3}\d")  # 4+ dígitos, ainda que separados por . - espaço


def validar_nome_lista(s: str) -> str:
    s = (s or "").strip()
    if not s or len(s) > 60 or _PESSOA.search(s) or _EMAIL.search(s) or _DIGITOS.search(s):
        raise ValueError(_MSG)
    return s
