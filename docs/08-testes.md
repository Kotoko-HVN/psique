# Testes

## Como rodar

No servidor, na pasta do projeto:

```bash
docker compose run --rm cli python -m pytest -q
```

O serviço `cli` usa o papel owner e o banco **`psique_test`** (criado em `db/init/01-roles.sh`). A cada execução, `tests/conftest.py` apaga o schema desse banco e roda as migrações reais (`alembic upgrade head`), de modo que os testes exercitam o mesmo SQL de produção. Cada teste roda dentro de uma transação revertida no final (o `commit` vira savepoint). O banco real `psique` não é tocado.

Para um arquivo só: `docker compose run --rm cli python -m pytest -q tests/test_busca.py`.

## O que cada arquivo cobre

| Arquivo | Funções | O que verifica |
|---|---|---|
| `test_schema.py` | 6 | Índice parcial: só uma versão vigente por publicação (RN-N01); trigger impede DELETE de versão (RN-N02); busca ignora acento; vigência da versão propaga para as páginas; papel `psique_app` sem DELETE em publicação (conectando como `psique_app`); `recalcular_edicao_atual` deixa só a maior edição como atual (RF-N11) |
| `test_ingest_unit.py` | 5 | Detecção de página impressa (deslocamento, ausência de número, página dupla); regex de leis em vários formatos; reparo de hifenização |
| `test_ingest_db.py` | 3 | Ingestão idempotente (segunda execução pula) e páginas em branco; nova versão marca a anterior como não vigente mantendo as páginas antigas; um PDF corrompido não derruba o lote |
| `test_auth.py` | 12 | Cadastro e login; cadastro público não aceita curador; senha errada 401; rota protegida sem cookie 401; estudante não acessa admin 403; POST sem cabeçalho CSRF 403; desativar usuário derruba a sessão; limite de tentativas 429, e sucesso não zera o contador; troca de perfil derruba sessão; admin não se rebaixa; busca de município sem acento e hash argon2 |
| `test_busca.py` | 12 | Resultado traz página e trecho; acento e maiúsculas; frase entre aspas; consulta vazia ou só stopword; escape de HTML no trecho; só vigente por padrão e `anteriores`; edição antiga só com `anteriores`; filtro de eixo só com classificação confirmada; busca registra a consulta; busca e sugestões exigem login; busca por número de lei em várias grafias, também combinada com outro termo |
| `test_publicacoes.py` | 7 | PDF sem login 401; PDF de versão antiga acessível; ficha com edições e a atual; página devolve texto e id; citação ABNT usa a página impressa e cai para a do PDF; leis e eixos |
| `test_listas.py` | 6 | Filtro do nome da lista (CPF, "paciente", e-mail); nome válido; trecho fora do intervalo 422; lista de outro usuário 404; gestor não cria lista 403; apagar o próprio histórico |
| `test_curadoria.py` | 5 | Estudante não classifica 403; confirmar sugestão registra revisor e data; IA com ids inválidos é descartada; leis pendentes ordenadas por páginas; `trazer-lei` liga a lei à publicação (com HTML injetado, sem rede) |
| `test_lgpd.py` | 5 | Anonimiza só o que venceu e trunca a data; painel com k-anonimato por município e sem `usuario_id`; termo de um só usuário não aparece no ranking; gestor não vê o registro bruto 403; acesso ao bruto fica registrado |

São 61 funções de teste, que a pytest expande em **75 casos** (alguns parametrizados).

## Resultado atual

Último resultado registrado (relatório das Tasks 7-9, executado no servidor): **75 passed** em três execuções seguidas. Rode o comando acima para confirmar o número atual: ele deve terminar sem falhas.

## Teste de desempenho

`scripts/perf_busca.py` faz 3 rodadas de 50 termos reais (sigilo, `"Lei 10.216"`, acolhimento, território, CAPS, e outros) em `/api/busca` e imprime mediana, p95 e máximo, saindo com código 1 se o p95 passar de 2.000 ms (o requisito RNF-N01).

Para obter um cookie de sessão temporário e rodar:

```bash
# no servidor: gera um cookie válido para o usuário 1 (administrador), com 12 h de validade
docker compose run --rm cli python -c "from app.seguranca import criar_cookie; print(criar_cookie(1, 1))"
# com httpx instalado (no PC ou no servidor):
python scripts/perf_busca.py https://psique.kerlonr.com.br <valor_do_cookie>
```

Trate o cookie como senha: não o publique nem o guarde. Se o `versao_sessao` do usuário 1 não for 1, use o valor atual.

Medição registrada (150 buscas = 3 x 50 termos, contra a API no servidor): **mediana 34 ms, p95 126 ms, máximo 234 ms**. Requisito: 2 s; meta interna: p95 abaixo de 300 ms. O resultado de ponta a ponta pelo túnel inclui a latência de rede e é maior.

## Teste de fumaça do deploy

`bash scripts/smoke.sh [url]` (padrão `https://psique.kerlonr.com.br`) confere: `/api/saude` responde 200; a página inicial responde 200; `/api/busca` sem login responde 401; o título da página contém "Psique". Termina com `SMOKE OK`. É executado ao final do `scripts/deploy.sh`.

## O que não é coberto por teste automatizado

- **Front-end:** foi verificado manualmente no navegador (relatórios das Tasks 10 a 13); não há suíte automatizada (unitária ou E2E) no repositório.
- **Extração de PDFs reais:** os testes usam PDFs gerados em memória; a ingestão dos 41 PDFs reais foi conferida por contagem (5.683 páginas, 5.549 com texto, 96,3% com página impressa).
- **Chamada real ao Ollama e ao Planalto:** os testes injetam a resposta (HTTP simulado e HTML de exemplo).
- **Anonimização agendada às 03:30:** o agendador não é exercitado; a função que ele chama é testada (`test_anonimiza_so_vencidos`).
- **Permissão de DELETE em `publicacao_categoria` para `psique_app`:** não testada, e é um defeito conhecido (veja [04-modelo-de-dados.md](04-modelo-de-dados.md)).
