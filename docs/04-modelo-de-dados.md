# Modelo de dados

Entregável acadêmico (Banco de Dados EC4). Tudo aqui foi extraído de `api/app/models.py` e das migrações `api/alembic/versions/0001..0004`. O banco é PostgreSQL 16 com 19 tabelas.

## 1. Modelo conceitual (DER)

```mermaid
erDiagram
    FONTE_EMISSORA ||--o{ PUBLICACAO : "emite"
    TIPO_DOCUMENTO ||--o{ PUBLICACAO : "tipifica"
    OBRA |o--o{ PUBLICACAO : "agrupa edições"
    PUBLICACAO }o--o{ CATEGORIA_FONTE : "PUBLICACAO_CATEGORIA"
    PUBLICACAO ||--|{ VERSAO_ARQUIVO : "tem versões"
    VERSAO_ARQUIVO ||--o{ PAGINA : "contém"
    PUBLICACAO ||--o{ CLASSIFICACAO_EIXO : "é classificada"
    EIXO_TEMATICO ||--o{ CLASSIFICACAO_EIXO : "classifica"
    USUARIO |o--o{ CLASSIFICACAO_EIXO : "revisa"
    PUBLICACAO |o--o{ LEI : "é o texto de"
    LEI ||--o{ CITACAO_LEI : "é citada em"
    PAGINA ||--o{ CITACAO_LEI : "cita"
    MUNICIPIO |o--o{ USUARIO : "mora em"
    MUNICIPIO |o--o{ REGISTRO_CONSULTA : "origem"
    USUARIO |o--o{ REGISTRO_CONSULTA : "busca"
    USUARIO ||--o{ LISTA_LEITURA : "possui"
    LISTA_LEITURA ||--o{ TRECHO_SALVO : "reúne"
    PAGINA ||--o{ TRECHO_SALVO : "origem do trecho"
    ETIQUETA |o--o{ TRECHO_SALVO : "marca"
    USUARIO ||--o{ LOG_ACESSO_DADOS : "gera"
```

Leitura das cardinalidades principais:
- Uma publicação tem **uma ou mais** versões de arquivo; **exatamente uma** é vigente (RN-N01), garantido por índice parcial.
- Publicação e categoria são **N:N** (zero ou mais categorias, RF-N03).
- Uma obra agrupa **zero ou mais** publicações (edições); publicação sem obra é permitida (`obra_id` nulo).
- `registro_consulta.usuario_id` é **nulo** após a anonimização.
- Uma lei pode existir sem publicação (`lei.publicacao_id` nulo) até ser "trazida" ao acervo.

## 2. Modelo lógico

Convenção: `PK` chave primária, `FK` chave estrangeira, `UQ` único, `NN` não nulo. Todas as chaves primárias são `serial`, exceto a de `publicacao_categoria` (composta).

### Acervo

| Tabela | PK | FKs | UNIQUE | CHECK | Índices extras |
|---|---|---|---|---|---|
| `fonte_emissora` | id | — | nome | — | — |
| `tipo_documento` | id | — | nome | — | — |
| `obra` | id | — | — | — | — |
| `categoria_fonte` | id | — | nome | — | — |
| `publicacao` | id | tipo_id → tipo_documento; fonte_id → fonte_emissora; obra_id → obra (nulo) | arquivo_origem | — | `publicacao_titulo_trgm` GIN (titulo gin_trgm_ops) |
| `publicacao_categoria` | (publicacao_id, categoria_id) | publicacao_id → publicacao; categoria_id → categoria_fonte | — | — | — |
| `versao_arquivo` | id | publicacao_id → publicacao | hash_sha256; (publicacao_id, numero) `versao_publicacao_numero` | — | `versao_vigente_unica` UNIQUE parcial em (publicacao_id) WHERE vigente |
| `pagina` | id | versao_id → versao_arquivo | (versao_id, numero_pdf) | — | `pagina_busca` GIN (vigente, busca) |
| `eixo_tematico` | id | — | nome | — | — |
| `classificacao_eixo` | id | publicacao_id → publicacao; eixo_id → eixo_tematico; revisado_por → usuario (nulo) | (publicacao_id, eixo_id) | origem IN ('ia','curador'); situacao IN ('sugerida','confirmada','rejeitada') | — |
| `lei` | id | publicacao_id → publicacao (nulo) | (tipo_norma, numero, ano) | — | — |
| `citacao_lei` | id | lei_id → lei; pagina_id → pagina | (lei_id, pagina_id) | — | — |

### Pessoas e uso

| Tabela | PK | FKs | UNIQUE | CHECK | Índices extras |
|---|---|---|---|---|---|
| `municipio` | id | — | codigo_ibge | — | — |
| `usuario` | id | municipio_id → municipio (nulo) | — | perfil IN ('estudante','profissional','curador','gestor','encarregado','admin') | `usuario_email_lower` UNIQUE em lower(email) |
| `registro_consulta` | id | usuario_id → usuario (nulo); municipio_id → municipio (nulo) | — | — | — |
| `lista_leitura` | id | usuario_id → usuario | — | — | — |
| `etiqueta` | id | — | nome | — | — |
| `trecho_salvo` | id | lista_id → lista_leitura **ON DELETE CASCADE**; pagina_id → pagina; etiqueta_id → etiqueta (nulo) | — | — | — |
| `log_acesso_dados` | id | usuario_id → usuario | — | — | — |

Observações:
- Todas as demais FKs usam o comportamento padrão (`NO ACTION`): não se apaga o que ainda é referenciado.
- Como `lei.ano` aceita nulo (migração 0002, porque a citação só traz o número), o UNIQUE `(tipo_norma, numero, ano)` não impede duas leis iguais com ano nulo; a ingestão evita isso procurando a lei por número antes de criar.
- `lei.situacao_vigencia` não tem CHECK no banco; a API só aceita `não conferida`, `em vigor`, `revogada` e `alterada` (`routers/curadoria.py`).
- `etiqueta` vem preenchida pela migração: `citar`, `rever`, `importante`, `dúvida`, `ler depois`.

## 3. Dicionário de dados

### fonte_emissora
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| nome | text | não | Órgão que emitiu o documento (ex.: CFP/CREPOP, Presidência da República). Único |
| url | text | sim | Site da fonte |

### tipo_documento
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| nome | text | não | Ex.: referência técnica, documento para gestores, seminário, lei. Único |

### obra
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| titulo | text | não | Título da obra, que reúne as edições (RF-N11) |

### categoria_fonte
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| nome | text | não | Categoria como aparece no site da fonte. Único |

### publicacao
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| titulo | text | não | Título |
| tipo_id | int | não | FK para `tipo_documento` |
| fonte_id | int | não | FK para `fonte_emissora` |
| url_oficial | text | sim | Endereço da página oficial (RF-N01) |
| data_site | date | sim | Data em que apareceu no site da fonte |
| data_obra | text | sim | Ano ou data da obra (diferente da data do site, RN-N04) |
| data_conferencia_fonte | date | não | Data em que a cópia foi conferida com a fonte (RN-N03) |
| obra_id | int | sim | FK para `obra` (vínculo de edições) |
| edicao | int | não | Número da edição, padrão 1 |
| edicao_atual | boolean | não | Verdadeiro para a maior edição da obra, padrão verdadeiro |
| arquivo_origem | text | sim | Nome do PDF no catálogo; único |

### publicacao_categoria
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| publicacao_id | int | não | FK, parte da PK |
| categoria_id | int | não | FK, parte da PK |

### versao_arquivo
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| publicacao_id | int | não | FK para `publicacao` |
| numero | int | não | Ordem da versão dentro da publicação (1, 2, ...) |
| hash_sha256 | varchar(64) | não | Impressão digital do arquivo; único; detecta mudança (RF-N04) |
| caminho | text | não | Nome do PDF em `/pdfs` (ou a URL, no caso de lei) |
| tamanho_bytes | bigint | não | Tamanho do arquivo |
| vigente | boolean | não | Verdadeiro na versão que vale (RN-N01) |
| data_coleta | timestamptz | não | Quando foi coletada; padrão `now()` |

### pagina
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| versao_id | int | não | FK para `versao_arquivo` |
| numero_pdf | int | não | Posição da página no arquivo (RN-N07) |
| numero_impresso | text | sim | Número impresso na página; nulo se não detectado; pode ser faixa ("12–13") em páginas duplas |
| texto | text | não | Texto extraído; vazio se a página não tem texto |
| busca | tsvector | não | Gerada: `to_tsvector('pt_unaccent', texto)`, armazenada |
| vigente | boolean | não | Cópia desnormalizada da vigência da versão, mantida por trigger |

### eixo_tematico
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| nome | text | não | Nome do eixo; único |
| descricao | text | sim | Descrição usada também no pedido à IA |

### classificacao_eixo
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| publicacao_id | int | não | FK |
| eixo_id | int | não | FK |
| origem | text | não | `ia` ou `curador` (RF-N08) |
| situacao | text | não | `sugerida`, `confirmada` ou `rejeitada` |
| revisado_por | int | sim | FK para `usuario` que revisou |
| revisado_em | timestamptz | sim | Quando foi revisada |
| criado_em | timestamptz | não | Criação; padrão `now()` |

### lei
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| numero | int | não | Número da lei |
| ano | int | sim | Ano; nulo até a lei ser conferida na fonte |
| tipo_norma | text | não | Padrão `Lei` (comporta decreto, portaria, resolução) |
| ementa | text | sim | Ementa; preenchida quando a lei é trazida ao acervo |
| situacao_vigencia | text | sim | `não conferida`, `em vigor`, `revogada`, `alterada` (RN-N06) |
| data_conferencia | date | sim | Data da conferência na fonte oficial (RN-N06) |
| publicacao_id | int | sim | FK: a publicação que guarda o texto da lei (nulo = pendente) |

### citacao_lei
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| lei_id | int | não | FK |
| pagina_id | int | não | FK: página que cita a lei (RF-N13) |

### municipio
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| nome | text | não | Nome do município |
| codigo_ibge | varchar(7) | sim | Código IBGE; único |
| uf | varchar(2) | não | Padrão `RS` |

### usuario
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| nome | text | não | Nome |
| email | text | não | E-mail; único sem diferenciar maiúsculas |
| senha_hash | text | não | Hash argon2id da senha |
| perfil | text | não | Um dos seis perfis (CHECK) |
| municipio_id | int | sim | FK para `municipio` |
| municipio_texto | text | sim | Reserva para município fora da lista |
| ativo | boolean | não | Conta ativa; padrão verdadeiro |
| versao_sessao | int | não | Sobe a cada troca de perfil ou desativação; invalida cookies antigos |
| criado_em | timestamptz | não | Criação |

### registro_consulta
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| usuario_id | int | sim | Quem buscou; nulo após anonimização |
| termo | text | não | O que foi buscado |
| filtros | jsonb | sim | Filtros aplicados |
| total_resultados | int | sim | Quantas páginas casaram |
| duracao_ms | int | sim | Tempo da busca |
| perfil | text | sim | Perfil de quem buscou (cópia) |
| municipio_id | int | sim | Município de quem buscou (cópia) |
| criado_em | timestamptz | não | Quando; truncado ao dia após anonimizar |
| finalidade | text | não | Padrão "estatística de uso e melhoria do acervo" (RN-N05) |
| prazo_guarda | timestamptz | não | Padrão `now() + 90 dias` (RN-N05) |
| anonimizado | boolean | não | Verdadeiro depois da anonimização |

### lista_leitura
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| usuario_id | int | não | Dono |
| nome | varchar(60) | não | Nome da lista (passa pelo filtro de dados pessoais) |
| criado_em | timestamptz | não | Criação |

### etiqueta
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| nome | text | não | Lista fixa: citar, rever, importante, dúvida, ler depois |

### trecho_salvo
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| lista_id | int | não | FK com `ON DELETE CASCADE` |
| pagina_id | int | não | Página de origem |
| inicio | int | não | Posição inicial no texto da página |
| fim | int | não | Posição final (máximo de 2.000 caracteres de trecho) |
| etiqueta_id | int | sim | FK para `etiqueta` |
| criado_em | timestamptz | não | Criação |

O trecho é apenas uma referência (página, início, fim): o texto exibido sai sempre de `pagina.texto`. Não há coluna de texto livre (RNF-N03).

### log_acesso_dados
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | serial | não | Identificador |
| usuario_id | int | não | Quem acessou |
| acao | text | não | Ex.: `consulta_bruto` |
| recurso | text | sim | O que foi acessado |
| criado_em | timestamptz | não | Quando |

## 4. Gatilhos (triggers)

| Gatilho | Tabela | Quando | O que faz | Requisito |
|---|---|---|---|---|
| `versao_sem_delete` (função `versao_bloqueia_delete`) | `versao_arquivo` | BEFORE DELETE, por linha | Levanta exceção `RN-N02: versão não vigente nunca é apagada` | RN-N02 |
| `versao_vigente_propaga` (função `versao_propaga_vigente`) | `versao_arquivo` | AFTER UPDATE OF vigente, por linha | Copia `vigente` para todas as páginas da versão | RF-N05, busca |

Além dos gatilhos, o **índice único parcial** `versao_vigente_unica` impede duas versões vigentes na mesma publicação (RN-N01).

## 5. Papéis e permissões

| Papel | Usado por | Pode |
|---|---|---|
| **owner** (o usuário definido em `POSTGRES_USER`; chamado `psique_owner` na documentação) | `migrate` e `cli` (ingestão, seed, testes) | Tudo: cria tabelas, altera schema, insere versões e páginas |
| **`psique_app`** (criado em `db/init/01-roles.sh`, senha `APP_DB_PASSWORD`) | `api` | Ver abaixo |

Concessões da migração 0001 para `psique_app`:

```sql
GRANT USAGE ON SCHEMA public TO psique_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO psique_app;
REVOKE UPDATE ON versao_arquivo, pagina, log_acesso_dados FROM psique_app;
GRANT DELETE ON lista_leitura, trecho_salvo, registro_consulta TO psique_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO psique_app;
```

Resultado: a aplicação web não faz DDL; não apaga publicações, versões, páginas, usuários, eixos nem leis; não altera versões nem páginas (só a ingestão, via owner); não altera o log de acesso (apenas insere). Só apaga o que é do próprio usuário (listas, trechos, histórico de buscas). O banco `psique_test` é criado no mesmo script e pertence ao owner.

Limite conhecido: o `DELETE` em `publicacao_categoria` não foi concedido a `psique_app`; a edição de categorias de uma publicação pela Curadoria (`PATCH /api/publicacoes/{id}` com `categorias`) apaga e recria os vínculos, então falha em produção com "permission denied" enquanto não houver migração que conceda esse DELETE. Os testes rodam com o owner e não detectam isso.

## 6. Busca em texto completo: configuração `pt_unaccent`

Criada na migração 0001, com as extensões `unaccent`, `pg_trgm` e `btree_gin`:

```sql
CREATE TEXT SEARCH CONFIGURATION pt_unaccent (COPY = portuguese);
ALTER TEXT SEARCH CONFIGURATION pt_unaccent
  ALTER MAPPING FOR hword, hword_part, word WITH unaccent, portuguese_stem;
```

Ou seja, cada palavra passa primeiro por `unaccent` (remove acentos) e depois pelo radicalizador do português. A coluna `pagina.busca` é `GENERATED ALWAYS AS (to_tsvector('pt_unaccent', texto)) STORED`, com índice `GIN (vigente, busca)` (o `btree_gin` permite combinar a coluna booleana com o tsvector). A consulta usa `websearch_to_tsquery('pt_unaccent', ...)` (aspas, `-`, `or`), `ts_rank_cd` para ordenar e `ts_headline` para o trecho. O `pg_trgm` serve ao autocompletar de títulos (`publicacao_titulo_trgm` e função `similarity`).

## 7. Histórico das migrações

| Migração | Mudança |
|---|---|
| 0001 | Extensões, configuração FTS, 19 tabelas, índices, triggers, etiquetas fixas, GRANTs |
| 0002 | `versao_arquivo.numero` (NOT NULL, único por publicação); `lei.ano` passa a aceitar nulo |
| 0003 | `usuario.versao_sessao` |
| 0004 | `eixo_tematico.descricao` e `classificacao_eixo.criado_em` |
