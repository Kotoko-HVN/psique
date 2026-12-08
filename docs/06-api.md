# API

Conferida com `api/app/routers/` e `api/app/main.py`. Prefixo de todas as rotas: `/api`.

## Convenções

- **Sessão:** cookie `psique_sessao` (`HttpOnly`, `Secure`, `SameSite=Lax`, 12 h), criado em `POST /api/auth/entrar`. Sem cookie válido, usuário inativo ou `versao_sessao` desatualizada: **401**.
- **CSRF:** toda requisição que não seja `GET`, `HEAD` ou `OPTIONS` precisa do cabeçalho `X-Requested-With: psique`; sem ele, **403** `Cabeçalho CSRF ausente.`
- **Perfil insuficiente:** **403** `Sem permissão.`
- **Erros:** JSON `{"detail": "mensagem em português"}`. Validação do Pydantic devolve **422**.
- **Documentação interativa** (`/api/docs`, `/api/openapi.json`) só existe quando `AMBIENTE` não é `producao`.
- **Perfis:** `estudante`, `profissional`, `curador`, `gestor`, `encarregado`, `admin`. "Logado" = qualquer um deles.

## Autenticação e conta

| Método | Rota | Perfis | Entrada | Saída |
|---|---|---|---|---|
| GET | `/api/saude` | público | — | `{"ok": true}` |
| GET | `/api/municipios` | público | `q` (opcional; ignora acento) | até 20 `[{id, nome}]` |
| POST | `/api/auth/cadastro` | público | `{nome, email, senha (10 a 200), perfil: estudante\|profissional, municipio_id}` | 201 `{id, nome, email, perfil, municipio_id}`; 409 e-mail repetido; 422 município inválido |
| POST | `/api/auth/entrar` | público | `{email, senha}` | usuário público + cookie; 401 credenciais; 429 após 10 falhas em 5 min por IP |
| POST | `/api/auth/sair` | público | — | `{ok: true}` e apaga o cookie |
| GET | `/api/auth/eu` | logado | — | `{id, nome, email, perfil, municipio_id}` |
| GET | `/api/conta/historico` | logado | — | até 200 `[{id, termo, criado_em}]` do próprio usuário (não anonimizados) |
| DELETE | `/api/conta/historico` | logado | — | 204; apaga o histórico do próprio usuário |

## Busca e acervo

| Método | Rota | Perfis | Entrada | Saída |
|---|---|---|---|---|
| GET | `/api/busca` | logado | `q` (até 300), `pagina` (1..500, 20 por página), `eixo`, `categoria`, `tipo`, `fonte`, `anteriores` (bool) | `{total, tempo_ms, itens: [{pagina_id, publicacao_id, titulo, versao_id, versao_numero, vigente, edicao_atual, pagina_pdf, pagina_impressa, trecho_html, rank}], por_publicacao: [{publicacao_id, titulo, ocorrencias}], aviso}`. Registra a consulta (se `q` não vazio). `trecho_html` só contém a tag `<mark>`. Consulta vazia ou só com palavras irrelevantes devolve `aviso` e não registra |
| GET | `/api/sugestoes` | logado | `q` (até 100) | até 8 `[{id, titulo}]` (autocompletar de títulos) |
| GET | `/api/publicacoes` | logado | `q` (título), `eixo` (só confirmada), `categoria`, `tipo`, `fonte` | lista de resumos: `{id, titulo, tipo{id,nome}, fonte{id,nome}, data_site, data_obra, paginas, vigente_versao, vigente_versao_numero, edicao, eh_edicao_atual, eixos[{id,nome,origem,situacao}], categorias[{id,nome}]}` |
| GET | `/api/publicacoes/{id}` | logado | — | resumo + `url_oficial`, `data_conferencia_fonte`, `versoes[{id,numero,vigente,data_coleta,hash}]`, `edicoes[{publicacao_id,titulo,edicao,data_obra,atual}]`, `leis_citadas[{numero,ano,paginas,trazida}]`; 404 |
| GET | `/api/publicacoes/{id}/citacao` | logado | `pagina_pdf` (opcional) | `{citacao}` em ABNT; usa a página impressa da versão vigente |
| GET | `/api/versoes/{id}/pdf` | logado | — | arquivo PDF inline (`Cache-Control: private, max-age=3600`); 404. O nome do arquivo vem do banco, nunca do cliente |
| GET | `/api/versoes/{id}/paginas/{numero_pdf}` | logado | — | `{pagina_id, publicacao_id, numero_pdf, numero_impresso, vigente, versao_atual_id, texto}`; 404 |
| GET | `/api/leis` | logado | `situacao` (opcional) | `[{numero, ano, ementa, situacao, data_conferencia, publicacao_id, total_paginas, total_publicacoes}]` |
| GET | `/api/eixos` | logado | — | `[{id, nome}]` |

## Listas de leitura

Perfis permitidos: `estudante`, `profissional`, `curador`, `admin`. Gestor e encarregado recebem 403. Uma lista de outro usuário responde 404.

| Método | Rota | Entrada | Saída |
|---|---|---|---|
| GET | `/api/listas` | — | `[{id, nome}]` |
| POST | `/api/listas` | `{nome}` (até 60, passa pelo filtro de dados pessoais) | 201 `{id, nome}`; 422 se o nome for recusado |
| GET | `/api/listas/{id}` | — | `{id, nome, trechos: [{id, pagina_id, versao_id, publicacao_id, titulo, pagina_pdf, pagina_impressa, texto, etiqueta}]}` |
| PATCH | `/api/listas/{id}` | `{nome}` | `{id, nome}` |
| DELETE | `/api/listas/{id}` | — | 204; os trechos saem em cascata |
| POST | `/api/listas/{id}/trechos` | `{pagina_id, inicio, fim, etiqueta_id?}` (0 <= inicio < fim <= tamanho da página; no máximo 2.000 caracteres) | 201 trecho; 422 fora do intervalo ou etiqueta inválida |
| DELETE | `/api/trechos/{id}` | — | 204 |
| GET | `/api/etiquetas` | — | `[{id, nome}]` (lista fixa) |

## Curadoria

Perfis: `curador`, `admin`.

| Método | Rota | Entrada | Saída |
|---|---|---|---|
| POST | `/api/eixos` | `{nome, descricao?}` | 201 `{id, nome, descricao}`; 409 se já existe |
| PATCH | `/api/eixos/{id}` | `{nome?, descricao?}` | `{id, nome, descricao}`; 404 |
| POST | `/api/classificacoes` | `{publicacao_id, eixo_id}` | 201 `{id, origem: "curador", situacao: "confirmada"}`; grava revisor e data |
| GET | `/api/curadoria/sugestoes` | — | `[{id, publicacao_id, titulo, eixo{id,nome}, origem, situacao, criado_em}]` com situação `sugerida` |
| POST | `/api/classificacoes/{id}/confirmar` | — | `{id, situacao: "confirmada"}`; grava revisor e data |
| POST | `/api/classificacoes/{id}/rejeitar` | — | `{id, situacao: "rejeitada"}` |
| PATCH | `/api/publicacoes/{id}` | qualquer de `titulo, url_oficial, data_site, data_obra, data_conferencia_fonte, obra_id, edicao, categorias[ids]` | `{id, titulo}`; recalcula a edição atual da obra quando `obra_id` ou `edicao` mudam. Veja o limite conhecido sobre `categorias` em [04-modelo-de-dados.md](04-modelo-de-dados.md) |
| GET | `/api/curadoria/leis-pendentes` | — | `[{numero, ano, total_paginas, total_publicacoes, situacao}]` das leis sem publicação, da mais citada para a menos |
| PATCH | `/api/leis/{numero}` | `{situacao: "não conferida"\|"em vigor"\|"revogada"\|"alterada", data_conferencia, ementa?}` | `{numero, situacao, data_conferencia}`; 404 |

## Painel e privacidade

| Método | Rota | Perfis | Entrada | Saída |
|---|---|---|---|---|
| GET | `/api/painel/uso` | gestor, encarregado, admin | `dias` (1..365, padrão 30) | `{buscas_por_dia[{dia,total}], termos_top[{termo,total}] (termo com 3 ou mais usuários distintos), por_perfil[{perfil,total}], por_municipio[{municipio,total}] (menos de 5 usuários vira "Outros")}`; nunca devolve `usuario_id` |
| GET | `/api/privacidade/consultas` | encarregado | `pagina` (50 por página) | `{total, itens[{id, usuario_id, usuario_email, termo, criado_em, prazo_guarda, anonimizado}]}`; grava o acesso em `log_acesso_dados` |
| POST | `/api/privacidade/anonimizar-vencidos` | encarregado | — | `{anonimizados: N}` |
| GET | `/api/privacidade/acessos` | encarregado | — | até 200 `[{usuario_email, recurso, criado_em}]` |

## Administração

Perfil: `admin`.

| Método | Rota | Entrada | Saída |
|---|---|---|---|
| GET | `/api/admin/usuarios` | — | `[{id, nome, email, perfil, ativo, municipio_id}]` |
| PATCH | `/api/admin/usuarios/{id}` | `{perfil?, ativo?}` | usuário atualizado. Mudar perfil ou ativo incrementa `versao_sessao` (derruba sessões). 400 se o admin tentar rebaixar ou desativar a si mesmo; 404 |

## Comandos que não são HTTP

Executados no servidor (ver [00-COMO-USAR.md](00-COMO-USAR.md)): `seed`, `ingest <pasta>`, `sugerir-eixos`, `trazer-lei <número>`, em `python -m app.ingest.cli`.

## Upload de PDF (curador, admin)

| Método e rota | Entrada | Saída |
|---|---|---|
| `GET /api/curadoria/upload/opcoes` | — | `{tipos, fontes}` |
| `POST /api/curadoria/upload/analisar` | corpo = bytes do PDF (`application/pdf`, até 40 MB) | `{sha, paginas, bloqueio, avisos, semelhantes}` |
| `POST /api/curadoria/upload/{sha}/ia` | `{titulo}` | `{condiz, titulo_detectado, motivo}`; 503 se a IA estiver fora |
| `POST /api/curadoria/upload/{sha}/publicar` | `{titulo, tipo_id, fonte_id, data_obra?, url_oficial?, confirmar}` | 201 `{publicacao_id, titulo}`; 409 se duplicado ou aviso sem confirmação |

Regras em [a especificação](superpowers/specs/2026-12-07-upload-pdf-design.md).
