# Progresso do Psique

Arquivo de retomada: diz onde o trabalho parou. Atualizado ao fim de cada tarefa.
Plano: `docs/superpowers/plans/2026-11-24-psique.md` · Design: `docs/superpowers/specs/2026-11-24-psique-design.md`

## Estado (24/11/2026 ~04:05)

| Tarefa | Situação |
|---|---|
| 1 Esqueleto, repositório (github.com/kerlonr/psique, privado) | feito |
| 2 Modelo de dados + migrações 0001–0005 | feito |
| 3 Ingestão (41 pub., 5.683 pág., 6,9 s; PDFs imutáveis por hash em dados/versoes) | feito |
| 4 Autenticação, perfis, CSRF, rate limit | feito |
| 5 Busca FTS (p95 126 ms; consulta por nº de lei) | feito |
| 6 Publicações, leitor, citação ABNT | feito |
| 7 Listas/trechos/conta | feito |
| 8 Curadoria, IA de eixos (Ollama, 2 threads), Lei 10.216 trazida | feito (IA ainda sugerindo em background) |
| 9 Painel k-anônimo, privacidade, anonimização 90 dias | feito |
| 10–13 Front-end (tema dark âmbar) | feito |
| 14 Deploy + túnel psique.kerlonr.com.br | feito (no ar) |
| 15 UX + documentação | docs feitos; correções da rodada 1 de UX em andamento |
| Ops | limites de CPU/RAM no compose; vigia de carga no crontab (ops/vigia.sh) |

## Próximo passo

1. Terminar correções da UX rodada 1 (`.superpowers/sdd/2026-11-24-psique/ux-rodada-1-correcoes.md`), deploy, rodada 2 de UX.
2. Atualizar docs (arquivos versionados em dados/versoes, vigia, porta 8010) e revisão final.
3. LIMPEZA no PC e no servidor (lista no ledger `.superpowers/sdd/2026-11-24-psique/progress.md`).

## Como verificar

- Site: `bash scripts/smoke.sh`
- Testes: `ssh 192.168.1.150 'cd ~/projects/psique && docker compose run --rm cli python -m pytest -q'`
- Carga do servidor: `ssh 192.168.1.150 'tail ~/projects/psique/logs/vigia.log'`

- Servidor: `ssh 192.168.1.150 'cd ~/projects/psique && docker compose ps'`
