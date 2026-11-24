"""Mede a latência de /api/busca: `python scripts/perf_busca.py <url_base> <valor_do_cookie>`.

3 rodadas de 50 termos; imprime p50/p95 (ms, tempo de ponta a ponta) e sai com 1 se p95 > 2000.
"""
import statistics
import sys
import time

import httpx

TERMOS = [
    "sigilo", '"Lei 10.216"', "acolhimento", "território", "escuta qualificada", "CAPS",
    "saúde mental", "violência", "família", "criança", "adolescente", "medida socioeducativa",
    "atenção básica", "SUAS", "CRAS", "CREAS", "álcool e drogas", "população de rua",
    "racismo", "gênero", "povos indígenas", "quilombola", "trabalho", "escola", "educação",
    "prisional", "segurança pública", "desastres", "emergência", "trânsito", "idosos",
    "refúgio", "migração", "LGBT", "sexualidade", "avaliação psicológica", "código de ética",
    "interdisciplinar", "rede de atenção", "matriciamento", "supervisão", "formação",
    "políticas públicas", "direitos humanos", "luto", "suicídio", "prevenção", "oficina",
    "intersetorial", "vulnerabilidade",
]


def main() -> int:
    url, cookie = sys.argv[1].rstrip("/"), sys.argv[2]
    tempos = []
    with httpx.Client(base_url=url, cookies={"psique_sessao": cookie},
                      headers={"X-Requested-With": "psique"}, timeout=30) as c:
        for _ in range(3):
            for t in TERMOS:
                ini = time.perf_counter()
                r = c.get("/api/busca", params={"q": t})
                r.raise_for_status()
                tempos.append((time.perf_counter() - ini) * 1000)
    tempos.sort()
    p50 = statistics.median(tempos)
    p95 = tempos[int(len(tempos) * 0.95) - 1]
    print(f"{len(tempos)} buscas: p50={p50:.0f} ms p95={p95:.0f} ms max={tempos[-1]:.0f} ms")
    return 1 if p95 > 2000 else 0


if __name__ == "__main__":
    sys.exit(main())
