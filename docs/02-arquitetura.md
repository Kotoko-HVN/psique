# Arquitetura

## Visão dos containers

```mermaid
flowchart LR
    U[Usuário no navegador] -->|HTTPS| CF[Cloudflare]
    CF --> T[tunnel<br/>cloudflared]
    T -->|http :80| W[web<br/>nginx + SPA React]
    W -->|/api/* :8010| A[api<br/>FastAPI + APScheduler]
    A -->|psique_app| D[(db<br/>PostgreSQL 16)]
    A -.->|eixos e título do upload| O[Ollama no host<br/>qwen2.5:3b]
    A -->|lê e grava upload| P[/versoes<br/>PDFs por SHA-256/]
    M[migrate<br/>alembic upgrade head] -->|psique_owner| D
    C[cli<br/>ingestão, seed, testes] -->|psique_owner| D
    C --> P
    B[backup<br/>pg_dump diário] --> D
```

Serviços do `docker-compose.yml`: `db`, `migrate` (executa uma vez e sai), `api`, `web`, `tunnel`, `backup` e `cli` (perfil `cli`, só roda sob demanda). Só o `web` publica porta, e apenas em `127.0.0.1:8098`; o acesso público entra pelo túnel Cloudflare, sem abrir porta no roteador. O `api` escuta na porta interna **8010**, porque a 8000 é bloqueada entre containers pelo firewall do servidor. Cada serviço tem limites `cpus` e `mem_limit` no compose; a IA (Ollama) usa 2 threads e `keep_alive` de 30 s; o `ops/vigia.sh` (crontab do usuário) pausa jobs `psique-cli-run-*` sob carga alta. Os PDFs ficam em `dados/versoes/<sha256>.pdf` (volume `/versoes`: gravado pelo `cli` e pelo upload na `api`; envios não confirmados ficam em `pendentes/` por 24 h).

## Fluxo de uma busca

```mermaid
sequenceDiagram
    participant N as Navegador
    participant W as nginx (web)
    participant A as API (FastAPI)
    participant D as PostgreSQL
    N->>W: GET /api/busca?q="sigilo profissional"
    W->>W: IP real via CF-Connecting-IP; CSP e demais cabeçalhos
    W->>A: proxy http://api:8010
    A->>A: valida cookie assinado (usuario_atual)
    A->>D: 1) agrupa por publicação (count)
    A->>D: 2) top 20 por ts_rank_cd, depois ts_headline só nessas 20
    D-->>A: páginas, trechos
    A->>D: INSERT registro_consulta (termo, perfil, município, prazo 90 dias)
    A-->>N: JSON: itens, por_publicacao, total, tempo_ms
```

A consulta usa `websearch_to_tsquery('pt_unaccent', ...)` sobre `pagina.busca` (coluna gerada com índice GIN em `(vigente, busca)`). Números de lei viram `(10.216 | 10216)`. Veja [04-modelo-de-dados.md](04-modelo-de-dados.md).

## Por que cada escolha

| Escolha | Motivo |
|---|---|
| **PostgreSQL com FTS** em vez de Elasticsearch ou busca semântica | O acervo tem 5,6 mil páginas: o FTS nativo responde em dezenas de ms (p95 de 126 ms), mantém tudo em um banco só e permite constraints, triggers e transações no mesmo lugar. Sem serviço extra para operar no servidor de 7,6 GB compartilhado. |
| **Configuração `pt_unaccent`** | Busca por "saude" acha "saúde" e radicais do português (stemming), requisito do domínio. |
| **Coluna `busca` gerada e `pagina.vigente` desnormalizada** | O índice composto `(vigente, busca)` filtra versão antiga sem junção cara; um trigger mantém `vigente` sincronizado. |
| **`ts_headline` só nas 20 linhas da página** | É a parte cara da busca; calculada depois do `LIMIT`. |
| **FastAPI + SQLAlchemy 2 + Alembic** | Tipagem, validação com Pydantic, migrações versionadas. Migração em SQL explícito, porque coluna gerada, índices parciais, triggers e GRANTs não cabem no ORM. |
| **React + Vite + TypeScript, pdf.js** | Leitor de PDF com destaque do termo no navegador; ⌘K e telas por perfil. O leitor é carregado sob demanda (JS inicial de 248 kB). |
| **Dois papéis no banco** (`psique_owner`, `psique_app`) | Menor privilégio: a API não faz DDL, não altera versões nem páginas e não apaga acervo. Veja a seção de papéis em [04-modelo-de-dados.md](04-modelo-de-dados.md). |
| **Tudo em Docker Compose** | Subida reproduzível num servidor novo com `docker compose up -d --build`. |
| **Túnel Cloudflare em container** | Publica o site sem abrir portas e sem certificado para gerenciar. |
| **Upload pelo site só para curador/admin, CLI para o lote** | O upload bloqueia duplicado (hash e similaridade de texto) antes de publicar; a CLI continua idempotente e é o caminho para versões novas. |
| **IA local (Ollama) só para sugerir** | Sem custo nem envio de dados a terceiros; sugestão nunca vira classificação sem revisão humana. |
| **Um único worker uvicorn** | O agendador de anonimização (APScheduler, 03:30) roda uma vez só; o limite de tentativas de login fica em memória, coerente com um worker. |

## Comparação com o repositório de referência

O colega publicou `joaocostodio/acervo-psico-app`. O Psique **não é fork**: foi reescrito partindo dos mesmos requisitos. Principais melhorias:

| Ponto | Referência (colega) | Psique |
|---|---|---|
| Execução | Aplicação rodada direto no host | Tudo em Docker Compose, com healthchecks e `restart` |
| Credencial do banco | Superusuário no `.env` usado pela aplicação | `psique_owner` só em `migrate` e `cli`; a API usa `psique_app` sem DDL, sem DELETE no acervo e sem UPDATE em versões e páginas |
| Testes | Sem suíte automatizada | 87 testes pytest (última execução) contra Postgres real, incluindo permissões por perfil e papéis do banco |
| CSP | Scripts inline | `script-src 'self' 'wasm-unsafe-eval'`, sem script inline (o bundle do Vite é externo) |
| Fontes | Google Fonts (vaza visitante para o Google) | Inter e JetBrains Mono self-hosted |
| Limite de tentativas de login | Por endereço visto pela aplicação | Por IP real do visitante (`CF-Connecting-IP`, aceito só da rede do túnel) |
| Front-end | HTML/JS sem estrutura | React + TypeScript com guardas de rota por perfil |
| LGPD | — | Prazo de guarda, anonimização automática, k-anonimato, log de acesso ao dado bruto |
| Versões e edições | — | Trigger bloqueia DELETE de versão; índice parcial garante uma vigente; edição atual calculada |

(As colunas da referência descrevem o que o spec do projeto registrou ao decidir não fazer fork; não foram reauditadas linha a linha neste documento.)

## Segurança em camadas (resumo)

Cloudflare/túnel, nginx (CSP, HSTS, `nosniff`), cookie `HttpOnly; Secure; SameSite=Lax` com 12 h, cabeçalho CSRF `X-Requested-With: psique`, `require_perfil` por rota, argon2 nas senhas e papéis mínimos no banco. Detalhes e limites em [07-deploy-e-seguranca.md](07-deploy-e-seguranca.md).
