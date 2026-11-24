# Psique — Design do portal do acervo CREPOP

Data: 24/11/2026 · Projeto integrador Banco de Dados EC4 (SETREM 2026-2) × Psicologia
Fonte dos requisitos: `relatorio-necessidades-portal (1).pdf` (Prof. Jonas), 23 requisitos do núcleo.
Base de referência (não é fork): `github.com/joaocostodio/acervo-psico-app`.
Base de arquitetura: projeto CuidAtiva no servidor (`~/projects/cuidativa`).

## 1. Intenção

Psicólogas de CRAS/CAPS/escolas precisam citar a frase e a página exata das Referências
Técnicas do CREPOP, na edição que vale. Hoje elas baixam PDFs de 24 a 336 páginas e
procuram à mão. Psique é o portal que organiza as 41 publicações (5.551 páginas
pesquisáveis), busca por palavra em menos de 2 s e devolve publicação, versão, página do
arquivo, página impressa e trecho, sempre com o endereço oficial à vista.

O nome vem de Psique, a alma no mito grego e a origem da palavra psicologia. O símbolo é a
borboleta.

## 2. Objetivos, não-objetivos, anti-objetivos

**Objetivos**
- Atender os 23 requisitos do núcleo (RF-N01..13, RNF-N01..03, RN-N01..07), cada um
  rastreado até uma tabela, um endpoint e um teste (matriz em `docs/09-rastreabilidade.md`).
- Tomar posição documentada nos 4 conflitos do relatório (seção 6).
- Busca com p95 abaixo de 300 ms no acervo atual (meta interna; o requisito é 2 s).
- Rodar em `192.168.1.150` via `docker compose`, publicado em `https://psique.kerlonr.com.br`.
- Visual dark minimalista no estilo Termius/Prism, com acento âmbar.
- Documentação completa em português.

**Não-objetivos**
- Assistente de chat/RAG e busca semântica por embeddings (decisão do questionário).
- Upload de PDF pela web. A ingestão é por comando no servidor.
- Trazer as 161 leis citadas. Só a Lei 10.216 entra como documento; as demais ficam na fila.

**Anti-objetivos (falha mesmo que funcione)**
- Qualquer campo de texto livre onde caiba nome de pessoa atendida (RNF-N03).
- Versão antiga apagada ou inacessível (RN-N02).
- Gestora conseguindo ligar uma busca a uma pessoa.
- Busca que devolve só o PDF inteiro, sem a página.

## 3. Restrições

- Servidor: Ubuntu, 6 cores, 7,6 GB de RAM compartilhada com outros 6 apps. Docker 29 e
  Compose v5. `sudo` pede senha; tudo roda em containers do usuário `server`.
- Portas: `127.0.0.1:8098` (livre). Nada exposto em `0.0.0.0`.
- Túnel: container `cloudflare/cloudflared` no próprio compose, como no cubo3. O túnel
  `psique` é criado com o `~/.cloudflared/cert.pem` já existente. Rota DNS:
  `psique.kerlonr.com.br`. Não fica atrás do Cloudflare Access: o app é público com login
  próprio.
- Ollama já roda no host (`qwen2.5:3b`). Os containers o acessam por `host.docker.internal`.
- PDFs ficam fora do git: `~/projects/psique/dados/acervo/` no servidor.
- O código vive no repositório GitHub privado novo `psique`, que não é fork do colega.

## 4. Abordagens consideradas

| | Abordagem | Troca | Decisão |
|---|---|---|---|
| A | Projeto novo no molde do CuidAtiva: compose completo, FastAPI + SQLAlchemy + Alembic, React/Vite, Postgres FTS | Mais trabalho hoje; arquitetura reproduzível e defensável | **Escolhida** pelo usuário |
| B | Fork do repo do colega + Docker | Rápido no início; herda os problemas (CSP inline, superuser no .env, sem testes, front vanilla a reescrever) | Descartada |
| C | Monólito FastAPI + Jinja/HTMX | Deploy simples; difícil chegar ao visual Termius (⌘K, painéis, viewer) | Descartada |

## 5. Arquitetura

```
Internet ─▶ Cloudflare ─▶ [tunnel] cloudflared ─▶ [web] nginx :80 (127.0.0.1:8098)
                                                    ├─ /        → SPA React (estático)
                                                    └─ /api/*   → [api] FastAPI :8000
                                                                    ├─▶ [db] PostgreSQL 16
                                                                    ├─▶ volume pdfs (ro)
                                                                    └─▶ Ollama host (só sugestão de eixos)
[migrate]  alembic upgrade head (one-shot, antes da api)
[backup]   pg_dump diário, retenção de 14 dias (padrão CuidAtiva, gravando .tmp e depois renomeando)
[jobs]     o mesmo container da api roda o agendador (APScheduler): anonimização diária (LGPD)
ingestão:  docker compose run --rm api python -m app.cli ingest /pdfs
```

**Serviços do compose:** `db`, `migrate`, `api`, `web`, `backup`, `tunnel`. Cada um tem
healthcheck, `restart: unless-stopped`, imagem com versão fixa e usuário não-root na api.

**Papéis no banco (menor privilégio):**
- `psique_owner`: dono do schema, usado só por `migrate` e pela ingestão CLI.
- `psique_app`: usado pela api. Tem SELECT/INSERT/UPDATE e não tem DDL. Não tem DELETE nas
  tabelas do acervo. O RN-N02 é reforçado por trigger que bloqueia DELETE em `versao_arquivo`.
- As senhas ficam em `.env` (fora do git); o `.env.example` vai documentado.

**Stack com versões fixas:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, psycopg 3,
pdfplumber (ou pypdfium2, se mais rápido), argon2-cffi, APScheduler, pytest. Front:
React 18 + Vite + TypeScript, react-router e pdf.js (`pdfjs-dist`). Fontes Inter e JetBrains
Mono **self-hosted** (nada de Google Fonts; o colega vaza visitante para o Google).

## 6. Decisões sobre os 4 conflitos

1. **Gestora × Encarregado (RN-N05, RF-N10).** `registro_consulta` guarda usuário, termo,
   data, perfil e município, com finalidade declarada ("estatística de uso e melhoria do
   acervo") e `prazo_guarda` de 90 dias. Um job diário anonimiza o vencido: apaga o
   `id_usuario` e mantém termo, perfil, município e data truncada para o dia. A gestora vê
   só agregados. Município com menos de 5 usuários distintos aparece como "outros"
   (k-anonimato). O encarregado LGPD vê o bruto e o log de acesso a ele. O usuário pode
   apagar o próprio histórico na tela de conta.
2. **Psicóloga × Curador (RN-N01/02, RF-N05/11).** A busca traz só a versão vigente de
   publicações que não foram substituídas por edição mais recente. A chave "incluir edições
   e versões anteriores" amplia a busca. Versão ou edição antiga abre normalmente, com
   faixa "Não vigente → ver edição atual". Citações antigas continuam válidas.
3. **Pressa × Revisão (RF-N08).** A IA (Ollama `qwen2.5:3b`) gera sugestões de eixo para as
   38 publicações não classificadas. Elas entram com `origem = 'IA'` e `situacao = 'sugerida'`.
   Só o curador as converte em `confirmada` (passa a `origem_revisao = curador`, com quem e
   quando). A interface e as estatísticas separam "confirmada" de "sugestão da IA".
4. **Estudante × Encarregado (RNF-N03).** Não há campo de texto livre de anotação. A
   estudante salva trechos (referência a página + intervalo do texto original) em listas de
   leitura, com etiquetas de uma lista fixa (citar, rever, importante, dúvida, ler depois).
   O nome da lista tem até 60 caracteres e passa por um filtro que rejeita dígitos em
   sequência (CPF/telefone), e-mail e padrões "Sr./Sra./paciente". O filtro está documentado
   como mitigação, não como garantia.

## 7. Modelo de dados (resumo; o DER completo vai em `docs/04-modelo-de-dados.md`)

**Acervo**
- `fonte_emissora` (CREPOP/CFP, Planalto...) ← RF-N02
- `tipo_documento` (referência técnica, seminário, lei, resolução, código de ética...)
- `publicacao`: título, tipo, fonte, `url_oficial`, `data_site`, `data_obra`,
  `data_conferencia_fonte`, `obra_id` ← RF-N01, RN-N03, RN-N04
- `obra` + `publicacao.numero_edicao`: agrupa edições da mesma obra; a mais recente é
  calculada ← RF-N11
- `categoria_fonte`, `publicacao_categoria` (N:N, zero ou mais) ← RF-N03
- `versao_arquivo`: hash SHA-256, caminho, tamanho, `vigente bool`, `data_coleta`. Índice
  único parcial `(publicacao_id) WHERE vigente` ← RF-N04, RF-N05, RN-N01. Trigger impede
  DELETE ← RN-N02
- `pagina`: versão, `numero_pdf`, `numero_impresso` (texto, nulo se não detectado),
  `texto`, `busca tsvector GENERATED`, GIN ← RF-N06, RN-N07
- `eixo_tematico`, `classificacao_eixo` (publicação, eixo, origem IA/curador, situação,
  revisado_por, revisado_em) ← RF-N07, RF-N08
- `lei` (número, ano, tipo de norma, ementa, situação de vigência, `data_conferencia`,
  `publicacao_id` nulo até ser trazida) e `citacao_lei` (lei, página) ← RF-N12, RF-N13, RN-N06

**Pessoas e uso**
- `usuario`: nome, e-mail único, hash argon2, `perfil` (profissional, estudante, curador,
  gestor, encarregado, admin), município (tabela `municipio` IBGE RS + texto livre
  controlado), `ativo` ← RF-N09
- `registro_consulta`: usuário (nulo após anonimizar), termo, filtros, total de resultados,
  duração em ms, criado_em, `prazo_guarda`, finalidade ← RF-N10, RN-N05
- `lista_leitura`, `trecho_salvo` (página, início, fim, etiqueta_id), `etiqueta` (fixa)
- `log_acesso_dados` (quem do LGPD/gestão viu o quê e quando)

## 8. Busca rápida (RNF-N01)

- Configuração FTS `pt_unaccent` = `portuguese` + `unaccent`. A coluna `pagina.busca` é
  gerada (`to_tsvector('pt_unaccent', texto)`), com índice GIN. A hifenização de fim de
  linha é reparada na ingestão, não na coluna gerada.
- A consulta usa `websearch_to_tsquery` (aspas viram frase, `-` exclui, `or`).
- Filtro de vigência por coluna desnormalizada `pagina.vigente` (atualizada quando a
  versão muda), com índice GIN composto via `btree_gin` em `(vigente, busca)`.
- O ranking usa `ts_rank_cd`. `ts_headline` roda **só nas 20 linhas da página de
  resultados** (CTE com LIMIT antes do headline), porque é a parte cara.
- Agrupamento por publicação (as "N páginas nesta publicação") em uma segunda consulta leve.
- Reserva `pg_trgm` em `publicacao.titulo` para autocompletar no ⌘K.
- Teste de desempenho automatizado: 50 termos reais do relatório ("sigilo", "Lei 10.216",
  "acolhimento"...), p95 abaixo de 300 ms, roda na CI local e no servidor.
- Cache HTTP curto (`Cache-Control: private, max-age=60`) e sem cache server-side, porque
  a busca é registrada (RF-N10).

## 9. Ingestão

Comando `python -m app.cli ingest <pasta>`, idempotente:
1. Calcula o hash SHA-256 de cada PDF. Se o hash existe, pula. Se a publicação existe e o
   hash é novo, cria nova versão vigente e marca a anterior como não vigente (RF-N04/05).
2. Lê os metadados de `dados/catalogo.yaml`: título, URL oficial, datas, categorias e
   vínculo de edição, montados a partir dos nomes de arquivo + site do CREPOP e versionados
   no git.
3. Extrai o texto por página (processos paralelos), repara a hifenização e detecta o número
   impresso pelo rodapé/cabeçalho (heurística de deslocamento constante; páginas duplas
   tratadas).
4. Extrai citações de lei por regex (`Lei n[º°o.]* ?\d{1,2}\.?\d{3}`) para `citacao_lei`.
5. Comando `sugerir-eixos`: chama o Ollama com título + sumário e grava sugestões `IA`.
6. Comando `trazer-lei 10216`: baixa do planalto.gov.br, cria a publicação, a versão e as
   páginas, com a vigência conferida.

Meta: as 41 publicações em menos de 10 min no servidor.

## 10. Perfis e permissões

| Ação | Estudante | Profissional | Curador | Gestor | Encarregado | Admin |
|---|---|---|---|---|---|---|
| Buscar, ler, citar | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Listas e trechos salvos | ✓ | ✓ | ✓ | – | – | ✓ |
| Classificar eixos, editar catálogo, edições, leis | – | – | ✓ | – | – | ✓ |
| Painel de uso agregado | – | – | – | ✓ | ✓ | ✓ |
| Registro bruto de consultas | – | – | – | – | ✓ | – |
| Gerir usuários e perfis | – | – | – | – | – | ✓ |

O cadastro público cria só estudante ou profissional. RNF-N02 é garantido no backend
(dependência `require_perfil`) e testado.

## 11. Telas (dark, acento âmbar `#f5b14c`, fundo `#0c0b09`, superfície `#161411`)

Layout tipo Termius: sidebar fina à esquerda, conteúdo central, painel de detalhe à
direita, paleta de comandos ⌘K global.

1. **Entrar / Criar conta.**
2. **Busca**: campo grande, filtros (eixo, categoria, tipo, fonte, "incluir anteriores"),
   resultados por página com trecho destacado, badge de página PDF e impressa e botão
   "Citar ABNT".
3. **Leitor**: pdf.js com o termo destacado, navegação entre ocorrências, página impressa
   e de arquivo, faixa de vigência, link oficial e data de conferência.
4. **Acervo**: catálogo com filtros, ficha da publicação (versões, edições, eixos com
   selo IA/curador, leis citadas).
5. **Minhas listas**: trechos salvos e etiquetas.
6. **Curadoria**: fila de sugestões da IA (aceitar/rejeitar), eixos, catálogo, vínculos de
   edição, fila de leis citadas não trazidas.
7. **Painel de uso** (gestora): buscas por dia, termos mais buscados, perfis, municípios
   com k-anonimato.
8. **Privacidade** (encarregado): registro bruto, prazo, anonimização manual, log de acesso.
9. **Admin**: usuários e perfis.
10. **Conta**: dados, apagar o próprio histórico, política de privacidade.

## 12. Segurança

- Sessão em cookie `HttpOnly; Secure; SameSite=Lax`, assinado, com 12 h de validade.
  Proteção CSRF por header `X-Requested-With` + checagem de Origin.
- Senhas em argon2id. Rate limit de login por IP real: nginx define o IP via
  `CF-Connecting-IP` apenas vindo da rede do túnel; o header do cliente nunca é confiado.
- CSP estrita, sem `unsafe-inline` em script (Vite gera os bundles). Fontes self-hosted.
  Headers de segurança no nginx.
- PDFs servidos pela api via `id` (o caminho vem do banco, nunca do cliente).
- `/docs` (OpenAPI) só fora de produção.

## 13. Testes

- **pytest** (api): unitários (detecção de página impressa, regex de leis, filtro de nome
  de lista, anonimização) e integração contra Postgres de teste (container), cobrindo
  permissões por perfil, versionamento (RN-N01/02), busca e LGPD.
- **Desempenho**: o script de 50 termos mede o p95.
- **E2E**: Playwright (headless) com fluxo cadastro → busca → abrir página → salvar trecho;
  curador aceita sugestão; gestora vê o painel.
- **Smoke de deploy**: `scripts/smoke.sh` contra `https://psique.kerlonr.com.br`.

## 14. Orquestração dos agentes

O orquestrador (sessão principal) mantém o plano e o arquivo de progresso, e despacha:
- **dev**: implementa uma tarefa do plano por vez, com testes.
- **tester**: roda as suítes, escreve os testes que faltam e reporta falhas com reprodução.
- **usuário-UX**: navega no app real (Playwright/Chrome) em cada perfil e devolve melhorias
  priorizadas. O orquestrador repassa ao dev as que cabem no escopo.

Economia de tokens: subagentes em Sonnet para tarefas mecânicas; relatórios curtos;
tarefas fechadas e independentes em paralelo; sem reler arquivos já conhecidos.

## 15. Retomada quando os tokens acabarem

- `docs/PROGRESSO.md` é a fonte de verdade: fase atual, tarefas feitas/pendentes, próximo
  passo exato e comandos de verificação. É atualizado e commitado ao fim de cada tarefa.
- Memória do Claude guarda o ponteiro para o projeto e para o PROGRESSO.
- Um agendamento recorrente na sessão (a cada ~30 min) dispara "retome pelo
  docs/PROGRESSO.md". Se o limite estourar, a próxima disparada após a liberação continua
  do ponto salvo.

## 16. Documentação (`docs/`)

01-visao-geral · 02-arquitetura · 03-guia-do-codigo · 04-modelo-de-dados (DER conceitual e
lógico em Mermaid, dicionário de dados) · 05-regras-e-decisoes (os 4 conflitos) · 06-api ·
07-deploy-e-seguranca · 08-testes · 09-rastreabilidade (requisito → tabela → endpoint →
teste) · PROGRESSO · README na raiz.

## 17. Deixado para o construtor

- Biblioteca de extração (pdfplumber vs pypdfium2), escolhida por medição.
- Heurística exata de página impressa (meta: igualar ou superar os 94% do colega).
- Catálogo inicial (`catalogo.yaml`): URLs e datas a partir do site do CREPOP e do
  relatório. Lacunas ficam marcadas `a conferir`.
- Lista de eixos: semente da planilha `revisao-vocabulario-e-eixos.xlsx` do repo de
  referência.
