# Deploy e segurança

## Subir do zero em um servidor novo

Pré-requisitos no servidor: Linux com Docker e Docker Compose v2, usuário que rode `docker` sem `sudo`, e (para o túnel) o `cloudflared` instalado no host com login feito na conta do domínio (`cloudflared tunnel login`, que gera `~/.cloudflared/cert.pem`). Opcional: Ollama no host, com o modelo `qwen2.5:3b`, só para `sugerir-eixos`.

```bash
# 1. Código em ~/projects/psique (do PC: bash scripts/sync.sh; ou git clone)
cd ~/projects/psique

# 2. Segredos
cp .env.example .env
nano .env                 # preencha todas as variáveis (veja a tabela abaixo)
chmod 600 .env

# 3. PDFs (ficam fora do git)
mkdir -p dados/acervo
# copie os 41 PDFs para dados/acervo/ (scp do PC)

# 4. Subir tudo (constrói as imagens; migrate cria o schema sozinho)
docker compose up -d --build
docker compose ps

# 5. Dados iniciais e ingestão
docker compose run --rm cli python -m app.ingest.cli seed
docker compose run --rm cli python -m app.ingest.cli ingest /pdfs
docker compose run --rm cli python -m app.ingest.cli trazer-lei 10216
docker compose run --rm cli python -m app.ingest.cli sugerir-eixos     # opcional, precisa do Ollama

# 6. Conferir
docker compose run --rm cli python -m pytest -q
curl -s http://127.0.0.1:8098/api/saude          # {"ok":true}
```

### Variáveis do `.env`

Gere cada segredo com `openssl rand -hex 32`. Nunca coloque o `.env` no git.

| Variável | Para que serve |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Banco e dono do schema (usado só por `migrate`, `cli` e `backup`) |
| `APP_DB_PASSWORD` | Senha do papel restrito `psique_app`, usado pela API |
| `SECRET_KEY` | Assina o cookie de sessão (mínimo 32 caracteres; a API não sobe sem ela). Trocar derruba todas as sessões |
| `ADMIN_EMAIL`, `ADMIN_SENHA` | Primeiro administrador criado pelo `seed` |
| `OLLAMA_URL`, `OLLAMA_MODELO` | Serviço de IA no host (padrão `http://host.docker.internal:11434`, `qwen2.5:3b`) |
| `AMBIENTE` | `producao` esconde `/api/docs`; qualquer outro valor mostra |
| `HTTP_PORT` | Porta local do site (padrão 8098), publicada só em `127.0.0.1` |

O `db/init/01-roles.sh` roda apenas no primeiro boot do banco (volume vazio): cria `psique_app` e o banco `psique_test`. Mudar `APP_DB_PASSWORD` depois exige `ALTER ROLE psique_app PASSWORD '...'` dentro do banco.

### Túnel Cloudflare

Roda **uma vez**, no servidor:

```bash
bash scripts/criar-tunel.sh
docker compose up -d tunnel
```

O script cria (se não existir) o túnel `psique`, copia a credencial para `deploy/tunnel.json` com permissão 600 (fora do git), cria a rota de DNS `psique.kerlonr.com.br` e grava o id do túnel em `deploy/cloudflared.yml`. Para outro domínio, edite `HOST` no script. O container do túnel roda como usuário 1000, dono do `tunnel.json`, e aponta para `http://web:80`. O site **não** fica atrás do Cloudflare Access: o controle de acesso é o login do próprio Psique.

Depois: `bash scripts/smoke.sh https://seu-dominio`.

### Atualizar o servidor depois

No PC: `bash scripts/deploy.sh` (sincroniza por `tar` + `ssh`, reconstrói, sobe e roda o smoke). O `sync.sh` não envia `.git`, `node_modules`, `dist`, PDFs, `.env` nem `.superpowers`.

## Camadas de segurança

| Camada | O que faz | Onde |
|---|---|---|
| Rede | Nada exposto em `0.0.0.0`; o site escuta só em `127.0.0.1:8098`; público só pelo túnel; `db` e `api` sem portas publicadas | `docker-compose.yml` |
| nginx | `Content-Security-Policy` (`default-src 'self'`; `script-src 'self' 'wasm-unsafe-eval'`, sem script inline; `frame-ancestors 'none'`), `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `server_tokens off`, corpo máximo de 1 MB em `/api/` | `web/nginx.conf` |
| IP real | `set_real_ip_from 172.16.0.0/12` + `CF-Connecting-IP`: só se confia no cabeçalho quando a requisição vem da rede do túnel; o nginx repassa o IP à API em `X-Forwarded-For` | `web/nginx.conf` |
| Fontes e scripts | Inter e JetBrains Mono self-hosted (nenhum pedido ao Google); pdf.js servido localmente | `web/` |
| Sessão | Cookie assinado (`itsdangerous`), `HttpOnly`, `Secure`, `SameSite=Lax`, 12 h; `versao_sessao` invalida cookies ao trocar perfil ou desativar | `app/seguranca.py`, `deps.py`, `routers/admin.py` |
| CSRF | Cabeçalho `X-Requested-With: psique` obrigatório em escritas (formulário de outro site não consegue enviá-lo) | `app/main.py` |
| Senhas | argon2id; resposta com tempo igualado para e-mail inexistente; mínimo de 10 caracteres | `app/seguranca.py`, `routers/auth.py` |
| Limite de login | 10 falhas em 5 min por IP real devolvem 429; só falhas contam | `routers/auth.py` |
| Autorização | `require_perfil(...)` em cada rota sensível; listas só do dono (404 para outro) | `app/deps.py`, routers |
| Banco | Papel `psique_app` sem DDL, sem DELETE no acervo, sem UPDATE em versões e páginas; trigger contra DELETE de versão | `0001_inicial.py` |
| Arquivos | O PDF é servido por id de versão; o caminho vem do banco e só o nome do arquivo é usado, sob `/pdfs` montado somente leitura | `routers/publicacoes.py` |
| XSS na busca | O trecho é escapado no servidor e só `<mark>` é liberado | `services/busca.py` |
| Container | A API roda como usuário não-root (uid 10001); imagens com versão fixa | `api/Dockerfile`, compose |
| LGPD | Prazo de 90 dias, anonimização, k-anonimato, log de acesso ao bruto, sem texto livre | [05-regras-e-decisoes.md](05-regras-e-decisoes.md) |
| Documentação da API | `/api/docs` desligado em produção | `app/main.py` |
| Backup | `pg_dump` diário, 14 dias, gravado em `.tmp` e renomeado só se completo, `umask 077` | serviço `backup` |

## Limites conhecidos

- **Limite de login em memória:** zera quando a API reinicia e vale por processo. Funciona porque há um único worker; com mais de um seria preciso uma tabela ou Redis. Não há limite no cadastro nem confirmação de e-mail.
- **Sem recuperação de senha por e-mail e sem autenticação em dois fatores.**
- **Backup no mesmo servidor:** protege contra erro de dado, não contra perda do disco. Copie `backups/` para outro lugar de vez em quando.
- **`style-src 'unsafe-inline'`:** a CSP permite estilos inline (necessário para o leitor de PDF); scripts inline continuam proibidos.
- **O owner do banco é o superusuário do cluster** (padrão da imagem do Postgres). Ele só é usado por `migrate`, `cli` e `backup`, nunca pela API.
- **Filtro do nome da lista é mitigação**, não garantia contra dado de pessoa atendida.
- **Qualquer usuário logado lê qualquer PDF** do acervo (são publicações públicas do CFP).
- **Cópia do PDF antigo** é sobrescrita se um PDF novo usar o mesmo nome (veja [00-COMO-USAR.md](00-COMO-USAR.md)).
- **DELETE em `publicacao_categoria` não concedido a `psique_app`:** a edição de categorias pela Curadoria falha até haver migração de GRANT (veja [04-modelo-de-dados.md](04-modelo-de-dados.md)).
- **Ollama sem autenticação** no host, acessível a partir dos containers por `host.docker.internal`; só o `cli` o usa na prática.
- **`trazer-lei` depende de planalto.gov.br:** quando foi testado, o servidor não alcançou o site (timeout); o comando só foi validado com HTML injetado nos testes. Se falhar, confira a saída de rede do servidor.
- **IA lenta:** `sugerir-eixos` leva cerca de 2 a 3 minutos por publicação em CPU.
- **Servidor compartilhado** (7,6 GB de RAM com outros aplicativos): a ingestão usa até 4 processos.
