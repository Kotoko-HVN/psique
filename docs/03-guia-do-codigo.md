# Guia do código

## Mapa de pastas

```
psique/
├── docker-compose.yml        serviços: db, migrate, api, cli, web, tunnel, backup
├── .env.example              modelo das variáveis (o .env real nunca vai ao git)
├── api/                      back-end Python (FastAPI)
│   ├── Dockerfile            imagem única psique-api:local (api, migrate e cli)
│   ├── requirements*.txt     dependências com versão fixa
│   ├── alembic/versions/     migrações 0001..0005 (SQL explícito)
│   ├── app/
│   │   ├── main.py           cria o app, CSRF, registra os routers, /api/saude
│   │   ├── config.py         variáveis de ambiente (Settings)
│   │   ├── db.py             engine e sessão (usuário psique_app)
│   │   ├── models.py         modelos SQLAlchemy das 19 tabelas + recalcular_edicao_atual
│   │   ├── seguranca.py      argon2 e cookie de sessão assinado (12 h)
│   │   ├── deps.py           usuario_atual e require_perfil
│   │   ├── jobs.py           agendador: anonimização diária às 03:30
│   │   ├── routers/          endpoints HTTP (um arquivo por assunto)
│   │   ├── services/         regras de negócio reutilizáveis
│   │   └── ingest/           carga de PDFs e comandos da CLI
│   └── tests/                suíte pytest
├── web/                      front-end React + Vite + TypeScript
│   ├── nginx.conf            proxy /api, cabeçalhos de segurança, fallback da SPA
│   └── src/                  App, auth, api.ts, navegacao.ts, pages/, components/
├── dados/                    catalogo.yaml, eixos.yaml, municipios_rs.csv (e acervo/ com os PDFs, fora do git)
├── db/init/01-roles.sh       cria psique_app e o banco psique_test no primeiro boot
├── deploy/cloudflared.yml    configuração do túnel (credencial tunnel.json fica fora do git)
├── scripts/                  deploy.sh, sync.sh, smoke.sh, criar-tunel.sh, perf_busca.py
└── docs/                     esta documentação
```

### Back-end: `api/app/`

| Arquivo | Para que serve |
|---|---|
| `routers/auth.py` | Cadastro, entrar, sair, `eu`, municípios; limite de tentativas |
| `routers/admin.py` | Listar e alterar usuários (perfil, ativo) |
| `routers/busca.py` | `/api/busca` (registra a consulta) e `/api/sugestoes` |
| `routers/publicacoes.py` | Lista, ficha, PDF, página, citação, leis, eixos |
| `routers/listas.py` | Listas de leitura, trechos salvos, etiquetas |
| `routers/conta.py` | Histórico de buscas do próprio usuário (ver, apagar) |
| `routers/curadoria.py` | Eixos, classificações, revisão de sugestões, edição do catálogo, leis |
| `routers/painel.py` | `/api/painel/uso` (agregados) |
| `routers/privacidade.py` | Registro bruto, anonimização manual, log de acessos |
| `services/busca.py` | Montagem da consulta FTS, ranking, trecho, sugestões |
| `services/citacao.py` | Referência ABNT |
| `services/filtro_texto.py` | Validação do nome da lista (bloqueia dados pessoais) |
| `services/lgpd.py` | Anonimização e agregados com k-anonimato |
| `services/ia_eixos.py` | Chamada ao Ollama para sugerir eixos |
| `services/leis_planalto.py` | Baixa a lei do Planalto e cria a publicação |
| `ingest/cli.py` | Comandos `seed`, `ingest`, `sugerir-eixos`, `trazer-lei` |
| `ingest/extrair.py` | Texto por página (PyMuPDF) e reparo de hifenização |
| `ingest/paginacao.py` | Detecção do número impresso (deslocamento dominante, página dupla) |
| `ingest/leis.py` | Regex de citações de lei |
| `ingest/catalogo.py` | Leitura do `catalogo.yaml` |

### Front-end: `web/src/pages/` (nomes das telas)

`Entrar`, `Cadastro`, `Busca`, `Leitor`, `Acervo`, `Ficha`, `Listas`, `Conta`, `Curadoria` (abas Sugestões da IA, Eixos, Catálogo, Leis pendentes), `Painel`, `Privacidade`, `Admin`. A fonte única de rotas, rótulos e perfis é `web/src/navegacao.ts`; chamadas HTTP passam por `web/src/api.ts`; sessão e guarda de rota em `web/src/auth.tsx`.

## Onde mexer para cada tipo de mudança

| Quero... | Mexa em |
|---|---|
| Adicionar PDF ou corrigir dados de uma publicação | `dados/catalogo.yaml`, depois `ingest` (veja [00-COMO-USAR.md](00-COMO-USAR.md)) |
| Mudar a lista de eixos iniciais | `dados/eixos.yaml` e rodar `seed` |
| Criar ou alterar tabela/coluna | Nova migração em `api/alembic/versions/` (nunca edite a antiga) e o modelo em `api/app/models.py`; lembre-se dos GRANTs para `psique_app` |
| Mudar a forma como a busca ranqueia ou filtra | `api/app/services/busca.py` |
| Mudar a regra de quem pode o quê | `require_perfil(...)` no router correspondente; testes em `api/tests/` |
| Novo endpoint | Arquivo em `api/app/routers/`, `include_router` em `main.py`, teste |
| Ajustar o formato da citação ABNT | `api/app/services/citacao.py` |
| Mudar prazo de guarda (90 dias) | Default de `registro_consulta.prazo_guarda` (nova migração) |
| Mudar k-anonimato do painel | `K_MINIMO` e `K_TERMO` em `services/lgpd.py` |
| Mudar o filtro de nome de lista | `services/filtro_texto.py` e `tests/test_listas.py` |
| Incluir outra lei no `trazer-lei` | Tabela `URLS` em `services/leis_planalto.py` |
| Nova tela ou item de menu | Página em `web/src/pages/`, rota em `App.tsx`, entrada em `navegacao.ts` |
| Mudar cores e estilo | `web/src/theme.css` (tokens no início) |
| Mudar cabeçalhos de segurança (CSP) | `web/nginx.conf` (repetidos em cada `location`) |
| Mudar horário do backup | `command` do serviço `backup` em `docker-compose.yml` |
| Mudar modelo/URL do Ollama | `OLLAMA_MODELO` e `OLLAMA_URL` no `.env` |

## Ordem de leitura sugerida para quem chega agora

1. [04-modelo-de-dados.md](04-modelo-de-dados.md) (tudo parte das tabelas)
2. `api/app/models.py` e `api/alembic/versions/0001_inicial.py`
3. `api/app/services/busca.py` (o coração do produto)
4. `api/app/routers/` na ordem do menu do site
5. `api/tests/` (os testes documentam o comportamento esperado)
