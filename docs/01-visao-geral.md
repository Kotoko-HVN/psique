# Visão geral

## O problema

O CREPOP (Centro de Referência Técnica em Psicologia e Políticas Públicas, do Conselho Federal de Psicologia) publica Referências Técnicas que orientam psicólogas e psicólogos em CRAS, CREAS, CAPS, escolas e unidades de saúde. São documentos longos (de 24 a 336 páginas). Para citar o que uma referência diz sobre sigilo, hoje é preciso baixar o PDF e procurar à mão, e ainda conferir se aquela é a edição que vale: no site convivem duas referências do CAPS (2013 e a revisada de 2022) e duas de Povos Indígenas (2022 e 2ª edição de 2024).

O **Psique** é o portal que organiza essas publicações, permite pesquisá-las por palavra e devolve a página exata para citar, com o endereço oficial sempre à vista. O nome vem de Psique, a alma no mito grego e origem da palavra "psicologia"; o símbolo é a borboleta.

Contexto acadêmico: projeto integrador de Banco de Dados (EC4, SETREM, 2026-2) em parceria com a Psicologia, a partir do *Relatório de Necessidades* do Prof. Jonas. O relatório fixa 23 requisitos do núcleo (RF-N01..13, RNF-N01..03, RN-N01..07); a rastreabilidade de cada um está em [09-rastreabilidade.md](09-rastreabilidade.md).

## Perfis

Os cinco perfis do relatório são hipóteses de projeto, não pessoas reais. O sistema tem seis papéis (o sexto, admin, é operacional).

| Perfil | O que precisa | O que o Psique entrega |
|---|---|---|
| **Profissional** (psicóloga de serviço) | Achar a frase e a página, saber se está na edição certa | Busca por página, citação ABNT, faixa "Não vigente", filtro de edições |
| **Estudante** | Guardar trechos e voltar neles | Listas de leitura com etiquetas fixas, sem anotação livre |
| **Curador** | Classificar por eixo, saber o que foi máquina e o que foi gente, não perder edição antiga | Fila de sugestões da IA, selos IA/Curador, eixos, catálogo, leis pendentes |
| **Gestor** | Mostrar que o portal é usado | Painel agregado (buscas por dia, termos, perfis, municípios) |
| **Encarregado** (LGPD) | Evitar que o histórico de busca identifique um caso | Registro bruto só para ele, com log de acesso, prazo de 90 dias, anonimização |
| **Admin** | Gerir contas | Tela de usuários e perfis |

## O que o portal faz

- Cataloga cada publicação com título, tipo, fonte emissora, endereço oficial, data no site, data da obra e data de conferência com a fonte.
- Guarda cada arquivo por hash SHA-256 e reconhece quando o PDF mudou: a versão antiga fica consultável como "não vigente" e nunca é apagada.
- Busca texto completo em português (ignora acentos e plurais), com frase entre aspas, exclusão com `-` e `or`, e devolve publicação, versão, página do PDF, página impressa e trecho destacado.
- Liga edições da mesma obra e marca a mais recente; a busca padrão olha só a vigente da edição atual.
- Classifica publicações por eixo temático, registrando se a classificação veio de IA (sugerida) ou de curador (confirmada).
- Registra as leis citadas em cada página, inclusive as que ainda não estão no acervo, e tem o comando `trazer-lei` e a Lei nº 10.216/2001 já foi trazida do Planalto como publicação própria (id 42, 3 páginas; o Planalto exige um User-Agent de navegador).
- Registra consultas com finalidade e prazo de guarda, anonimiza após 90 dias e só mostra à gestora números agregados com k-anonimato.

## O que o portal não faz (de propósito)

- Não aceita texto livre de anotação nem guarda dado de pessoa atendida (RNF-N03).
- Não tem chat nem busca semântica por IA; a IA só **sugere** eixos e **alerta** sobre título trocado no upload, e o curador decide.
- Não cria versão nova de publicação pela web: o upload do curador só cadastra documento novo; versões entram por comando no servidor.
- Não traz as 182 leis distintas detectadas nas citações; só a Lei 10.216 foi trazida como documento, e as outras ficam na fila de leis pendentes.

## Números reais (medidos no servidor)

| Medida | Valor |
|---|---|
| Publicações ingeridas | 41 |
| Páginas somando os PDFs | 5.683 |
| Páginas com texto pesquisável | 5.549 (134 sem texto extraível, entre elas um PDF escaneado) |
| Páginas com número impresso detectado | 5.342 de 5.549 (96,3%) |
| Tempo de ingestão (4 processos) | 6,9 s; segunda execução, 0,3 s com 41 puladas |
| Busca (150 consultas, 50 termos x 3 rodadas) | mediana 34 ms, p95 126 ms, máximo 234 ms (requisito: 2 s) |
| Lei nº 10.216 | citada em 52 páginas de 9 publicações (com `anteriores`; na busca padrão, 48 páginas em 7 publicações) |
| Citações de lei detectadas | 735 em 182 números de lei distintos |
| Municípios cadastrados | 498 (Rio Grande do Sul) |

Observação: o relatório do professor cita 5.551 páginas com texto e 161 leis distintas. A diferença para 5.549 e 182 vem do método de extração e da contagem por padrão de texto (os dois são aproximações), e não de falha de ingestão.

## Onde ver mais

- Como usar no dia a dia: [00-COMO-USAR.md](00-COMO-USAR.md)
- Como é construído: [02-arquitetura.md](02-arquitetura.md)
- Decisões sobre os conflitos entre perfis: [05-regras-e-decisoes.md](05-regras-e-decisoes.md)
