import threading

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from itsdangerous import BadSignature, URLSafeTimedSerializer

from app.config import settings

MAX_AGE = 12 * 3600
# perfil OWASP (19 MiB); hashes antigos seguem verificáveis (parâmetros ficam no hash)
_ph = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
_sem = threading.BoundedSemaphore(4)  # limita memória de hashes simultâneos
_ser = URLSafeTimedSerializer(settings.secret_key, salt="psique-sessao")


def hash_senha(senha: str) -> str:
    with _sem:
        return _ph.hash(senha)


def verificar_senha(hash_: str, senha: str) -> bool:
    try:
        with _sem:
            return _ph.verify(hash_, senha)
    except VerificationError:
        return False


def criar_cookie(usuario_id: int, versao_sessao: int) -> str:
    return _ser.dumps([usuario_id, versao_sessao])


def ler_cookie(valor: str) -> tuple[int, int] | None:
    try:
        uid, versao = _ser.loads(valor, max_age=MAX_AGE)
        return int(uid), int(versao)
    except (BadSignature, ValueError, TypeError):
        return None
