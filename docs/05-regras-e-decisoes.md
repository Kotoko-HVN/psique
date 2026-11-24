# Regras de negócio e decisões

O relatório do professor aponta quatro lugares onde as necessidades "não fecham" e pede que o modelo tome posição em cada um. Abaixo está a posição tomada, a justificativa e onde ela está implementada. Depois, a tabela de como cada regra de negócio (RN-N01..07) é garantida.

## As quatro tensões

### 1. Gestora × Encarregado de dados

**Conflito.** Ela quer saber quem usa e o que procura. Ele diz que, em município pequeno, essa informação identifica o caso.

**Posição.**
- Guarda-se o mínimo para estatística: usuário, termo, filtros, total, duração, perfil, município e data (RF-N10), com **finalidade declarada** ("estatística de uso e melhoria do acervo") e **prazo de guarda de 90 dias** (RN-N05).
- Vencido o prazo, um job diário (03:30) **anonimiza**: tira o vínculo com o usuário e trunca a data para o dia. Perfil, município e termo permanecem, para a estatística histórica.
- A gestora vê **somente agregados**: nunca recebe `usuario_id`. Município com menos de 5 usuários distintos aparece como "Outros"; um termo só entra no ranking se pelo menos 3 usuários distintos o buscaram (k-anonimato).
- O **encarregado** é o único perfil que vê o registro bruto, e cada acesso dele é gravado em `log_acesso_dados` antes de os dados serem devolvidos. O admin não vê o bruto.
- Qualquer pessoa pode apagar o próprio histórico (Conta).

**Justificativa.** Preserva a finalidade pedida pela gestora (quantos, de onde, procurando o quê) e reduz o risco de reidentificação: o dado que identifica tem prazo curto, acesso único e rastreado.

**Onde:** `api/app/services/lgpd.py` (`anonimizar_vencidos`, `uso`, `K_MINIMO=5`, `K_TERMO=3`), `api/app/jobs.py`, `api/app/routers/painel.py`, `api/app/routers/privacidade.py`, `api/app/routers/conta.py`; colunas em `registro_consulta`. Testes: `tests/test_lgpd.py`, `tests/test_listas.py::test_apagar_meu_historico`.

**Limite.** Consultas anonimizadas deixam de ter `usuario_id`, então não contam para o k-anonimato dos termos: um termo antigo buscado por poucas pessoas some do ranking com o tempo. O termo em si continua gravado (pode conter dado digitado pelo usuário), mas sem vínculo com a pessoa.

### 2. Psicóloga × Curador

**Conflito.** Ela quer ver só a edição que vale. Ele não deixa a antiga sumir, porque há documento citando a página dela.

**Posição.**
- **A busca padrão mostra só a versão vigente da edição mais recente.** A chave "incluir edições e versões anteriores" (`anteriores=true`) amplia a busca.
- **Nada é apagado.** Versão antiga fica marcada como não vigente; trigger bloqueia DELETE; a API não tem permissão de apagar nem de alterar versões e páginas.
- Qualquer versão ou edição antiga abre normalmente no leitor, com a faixa "Não vigente" e o atalho para a atual; a citação antiga continua válida.
- A ficha mostra todas as versões (com número e hash) e a linha do tempo das edições da obra.

**Justificativa.** O padrão atende quem quer a resposta certa hoje; a opção atende quem precisa conferir uma citação antiga. Quem decide o que é "atual" é o dado (`edicao_atual`, `vigente`), calculado, não escolhido em cada busca.

**Onde:** `services/busca.py` (`p.vigente AND pub.edicao_atual` quando `anteriores` é falso), `models.recalcular_edicao_atual`, `ingest/cli.py::_gravar`, gatilhos e índice em `alembic/versions/0001_inicial.py`, `routers/publicacoes.py` (PDF por versão, ficha). Testes: `test_busca.py::test_busca_so_vigente_por_padrao_e_anteriores`, `test_edicao_antiga_so_com_anteriores`, `test_schema.py`, `test_publicacoes.py::test_pdf_versao_antiga_acessivel`, `test_ingest_db.py::test_ingest_nova_versao`.

**Resolvido.** Cada versão tem arquivo próprio e imutável (`dados/versoes/<sha256>.pdf`), então o PDF antigo continua abrindo (ver [00-COMO-USAR.md](00-COMO-USAR.md), "Nova versão de um PDF").

### 3. Pressa × Revisão

**Conflito.** Faltam 38 publicações por classificar e a IA faz isso rápido. O curador não assina o que não revisou.

**Posição.**
- A IA (Ollama, `qwen2.5:3b`, local) sugere até 3 eixos por publicação, usando só os eixos cadastrados e o início do texto. Cada sugestão entra com `origem = 'ia'` e `situacao = 'sugerida'`.
- Só o curador (ou admin) transforma em `confirmada` (grava `revisado_por` e `revisado_em`) ou `rejeitada`. A classificação feita à mão pelo curador entra como `origem = 'curador'`.
- **Sugestão não revisada não é classificação confiável:** os filtros de eixo na busca e no acervo usam **somente `confirmada`**. A interface mostra selo tracejado "IA" para sugestão e sólido "Curador" para confirmada.
- A IA nunca confirma nada; ids de eixo inventados pelo modelo são descartados.

**Justificativa.** Ganha-se a velocidade da IA para montar a fila e mantém-se a responsabilidade humana sobre o que é publicado como classificação.

**Onde:** `ingest/cli.py::sugerir_eixos`, `services/ia_eixos.py`, `routers/curadoria.py` (`/curadoria/sugestoes`, `/classificacoes/{id}/confirmar|rejeitar`), CHECKs de `classificacao_eixo`. Testes: `test_curadoria.py` (`test_confirmar_sugestao_registra_revisor`, `test_ia_descarta_ids_invalidos`, `test_estudante_nao_classifica_403`), `test_busca.py::test_filtro_eixo_so_confirmada`.

### 4. Estudante × Encarregado de dados

**Conflito.** Ela quer anotar à vontade. Ele não aceita campo aberto onde caiba o nome de um paciente.

**Posição.**
- **Não existe campo de anotação livre.** A estudante salva **trechos** (referência a uma página e a um intervalo do texto original, até 2.000 caracteres) em **listas de leitura**, com **etiquetas de uma lista fixa** (citar, rever, importante, dúvida, ler depois).
- O texto mostrado sempre vem de `pagina.texto`, nunca de algo digitado.
- O único texto digitado é o **nome da lista** (até 60 caracteres), filtrado: rejeita 4 ou mais dígitos (inclusive separados por ponto, hífen ou espaço), e-mails e palavras como "sr", "sra", "paciente", "usuário/a", "atendido/a", "família de".
- O filtro é **mitigação, não garantia**: um nome próprio sem as palavras acima passa. Por isso a interface avisa e o relatório não promete mais do que isso.

**Justificativa.** Retira o canal de risco (texto livre longo) sem tirar a função de estudo (guardar e reencontrar trechos).

**Onde:** `services/filtro_texto.py`, `routers/listas.py`, tabela `trecho_salvo` (sem coluna de texto). Testes: `test_listas.py`.

## Como cada regra de negócio é garantida

| Regra | Onde é garantida | Arquivo | Teste |
|---|---|---|---|
| **RN-N01** Cada publicação tem exatamente uma versão vigente | **Banco:** índice único parcial `versao_vigente_unica` (no máximo uma). **Código:** a ingestão sempre cria a nova versão como vigente e desmarca a anterior na mesma transação (pelo menos uma) | `alembic/versions/0001_inicial.py`; `ingest/cli.py::_gravar` | `test_schema.py::test_uma_versao_vigente_por_publicacao`; `test_ingest_db.py::test_ingest_nova_versao` |
| **RN-N02** Versão não vigente nunca é apagada | **Banco:** trigger `versao_sem_delete`; `psique_app` sem DELETE nem UPDATE em `versao_arquivo` e `pagina`. **Arquivo:** PDF imutável por hash em `dados/versoes/<sha256>.pdf` (a `api` só lê) | `0001_inicial.py` | `test_schema.py::test_versao_nao_pode_ser_apagada`, `test_app_role_sem_delete_em_publicacao` |
| **RN-N03** Cópia de trabalho; exibe endereço oficial e data de conferência | **Banco:** `url_oficial`; `data_conferencia_fonte` NOT NULL. **Código:** ficha devolve os dois; o leitor os exibe; a citação inclui o endereço | `models.py`; `routers/publicacoes.py::ficha`; `services/citacao.py` | `test_publicacoes.py::test_ficha_lista_edicoes_e_atual`, `test_citacao_usa_pagina_impressa` |
| **RN-N04** Data no site e data da obra são distintas | **Banco:** colunas separadas `data_site` (date) e `data_obra` (text, aceita só o ano). **Código:** a citação prefere `data_obra` | `models.py`; `services/citacao.py` | `test_publicacoes.py` (citação) |
| **RN-N05** Registro de consulta tem finalidade e prazo de guarda | **Banco:** `finalidade` e `prazo_guarda` NOT NULL com defaults (90 dias). **Código:** anonimização diária e manual | `0001_inicial.py`; `services/lgpd.py`; `jobs.py`; `routers/privacidade.py` | `test_lgpd.py::test_anonimiza_so_vencidos`, `test_busca.py::test_busca_registra_consulta` |
| **RN-N06** Lei com situação de vigência e data de conferência | **Banco:** colunas `situacao_vigencia` e `data_conferencia` em `lei`. **Código:** curador as preenche; `trazer-lei` grava "em vigor" e a data de hoje | `routers/curadoria.py::alterar_lei`; `services/leis_planalto.py` | `test_curadoria.py::test_trazer_lei_liga_publicacao`, `test_leis_pendentes_ordena_por_paginas` |
| **RN-N07** Página do arquivo e página impressa são distintas | **Banco:** `numero_pdf` NOT NULL e `numero_impresso` (nulo se não detectado). **Código:** detecção por deslocamento dominante; a citação usa a impressa | `ingest/paginacao.py`; `services/citacao.py` | `test_ingest_unit.py::test_paginacao_*`, `test_publicacoes.py::test_citacao_cai_para_pdf_sem_impressa` |

## Decisões em aberto no relatório (o que o Psique assumiu)

| Ponto "a confirmar" | Decisão assumida |
|---|---|
| Valor de 2 s para a busca (RNF-N01) | Meta interna mais dura: p95 abaixo de 300 ms; medido 126 ms |
| Lista de eixos | Semente em `dados/eixos.yaml` (10 eixos, redigidos a partir da planilha do repositório de referência); o curador pode criar e renomear |
| Regra de lei vale para decreto, portaria, resolução (RF-N12) | O modelo comporta (`lei.tipo_norma`); só a Lei 10.216 foi trazida (publicação 42, 3 páginas) |
| O que fazer com lei que deixa de vigorar (RN-N06) | A situação "revogada" é registrada e exibida; nenhuma ação automática sobre o texto |
| Prazo de guarda e quem enxerga (RN-N05) | 90 dias; bruto só o encarregado; gestora só agregados |
