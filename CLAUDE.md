# Psique

Portal do acervo CREPOP. FastAPI + SQLAlchemy (`api/`), React + Vite (`web/`), PostgreSQL 16, nginx, Docker Compose, túnel Cloudflare. Detalhes em `docs/`; leia só o documento da área em que vai mexer (`docs/03-guia-do-codigo.md` diz onde).

## Modelos e tokens

O modelo barato coordena; o caro só pensa.

| Papel | Modelo | Faz | Não faz |
|---|---|---|---|
| Orquestrador (sessão principal) | Haiku ou Sonnet | recebe o pedido, delega, junta respostas, commita | desenhar arquitetura |
| `arquiteto` | Opus | plano, revisão, segurança | editar código: devolve instruções |
| `dev` | Sonnet | código e testes importantes | decidir arquitetura |
| `ajudante` | Haiku | localizar código, docs, rodar testes, ajustes mecânicos | mudar regra de negócio |

Os três estão em `.claude/agents/`. No Maestri: presets `Psique Orquestrador`, `Psique Arquiteto`, `Psique Dev`.

Peça ao agente a resposta curta (arquivo:linha e veredito), não o despejo de arquivos.

## Regras do projeto

- Testes e builds rodam no servidor (`ssh 192.168.1.150`), que tem o Docker e o banco.
- Testes: `docker compose run --rm cli python -m pytest -q` (usa o banco `psique_test`).
- Publicar: `bash scripts/deploy.sh` (envia, reconstrói, roda o smoke). Confirme com o dono antes e faça backup do banco.
- Servidor compartilhado, 6 CPUs e 8 GB: Ollama sempre com `num_thread: 2`.
- Versão de PDF nunca é apagada nem sobrescrita (trigger no banco).
- Nunca versionar `.env`, PDFs ou `deploy/tunnel.json`.
