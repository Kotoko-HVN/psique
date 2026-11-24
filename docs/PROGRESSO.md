# Progresso do Psique

Arquivo de retomada: diz onde o trabalho parou. Atualizado ao fim de cada tarefa.
Plano: `docs/superpowers/plans/2026-11-24-psique.md` · Design: `docs/superpowers/specs/2026-11-24-psique-design.md`

## Estado

| Tarefa | Situação |
|---|---|
| 1 Esqueleto, repositório, retomada | feito |
| 2 Modelo de dados + migração | feito (6 testes) |
| 3 Ingestão | em andamento |
| 4 Autenticação | pendente |
| 5 Busca | pendente |
| 6 Publicações/leitor | pendente |
| 7 Listas/conta | pendente |
| 8 Curadoria/IA/leis | pendente |
| 9 LGPD/painel | pendente |
| 10–13 Front-end | pendente |
| 14 Deploy + túnel + E2E | pendente |
| 15 UX + documentação | pendente |

## Próximo passo

Task 3 (ingestão). Testes: `docker compose run --rm cli python -m pytest -q` no servidor.

## Como verificar

- Servidor: `ssh 192.168.1.150 'cd ~/projects/psique && docker compose ps'`
