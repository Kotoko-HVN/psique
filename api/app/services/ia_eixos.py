"""Sugestão de eixos temáticos por LLM local (Ollama). Só sugere: o curador confirma."""
import json

import httpx

from app.config import settings


def _prompt(titulo: str, amostra: str, eixos: list[dict]) -> str:
    lista = "\n".join(f"{e['id']}: {e['nome']} - {e.get('descricao') or ''}" for e in eixos)
    return ("Você classifica publicações de psicologia e políticas públicas em eixos temáticos.\n"
            f"Eixos disponíveis (id: nome - descrição):\n{lista}\n\n"
            f"Título: {titulo}\nTrecho inicial:\n{amostra}\n\n"
            'Escolha até 3 eixos que melhor descrevem a publicação. Responda somente JSON no '
            'formato {"eixos": [ids]}, usando apenas ids da lista.')


def sugerir(titulo: str, amostra_texto: str, eixos: list[dict]) -> list[int]:
    r = httpx.post(f"{settings.ollama_url}/api/generate", timeout=300, json={
        "model": settings.ollama_modelo, "prompt": _prompt(titulo, amostra_texto, eixos),
        "stream": False, "format": "json", "keep_alive": "30s",
        # 2 threads: o servidor é compartilhado; com todas as threads o Ollama trava os outros apps
        "options": {"temperature": 0, "num_thread": 2}})
    r.raise_for_status()
    try:
        ids = json.loads(r.json()["response"]).get("eixos", [])
    except (ValueError, KeyError, AttributeError):
        return []
    validos = {e["id"] for e in eixos}
    saida: list[int] = []
    for i in ids if isinstance(ids, list) else []:
        if isinstance(i, int) and not isinstance(i, bool) and i in validos and i not in saida:
            saida.append(i)
    return saida[:3]
