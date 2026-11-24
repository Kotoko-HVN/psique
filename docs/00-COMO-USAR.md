# Como usar o Psique

Este guia é para quem **não** conhece o sistema por dentro. Cada passo diz o que fazer, o que digitar e o que você deve ver. Se algo não bater com o que você vê, vá direto para [Se o site cair](#se-o-site-cair).

## Sumário

1. [O que é o Psique](#o-que-é-o-psique)
2. [Acessar o site](#acessar-o-site)
3. [Primeiro acesso como administrador](#primeiro-acesso-como-administrador)
4. [Usar como psicóloga](#usar-como-psicóloga)
5. [Como estudante](#como-estudante)
6. [Como curador](#como-curador)
7. [Como gestora](#como-gestora)
8. [Como encarregado LGPD](#como-encarregado-lgpd)
9. [Como admin: promover usuários](#como-admin-promover-usuários)
10. [Operar o servidor](#operar-o-servidor)
11. [Perguntas frequentes](#perguntas-frequentes)
12. [Glossário](#glossário)

---

## O que é o Psique

O Psique é um site de busca para as 41 Referências Técnicas do CREPOP (Conselho Federal de Psicologia). Você digita uma palavra ou frase e ele mostra **em qual publicação, em qual página e com qual trecho** ela aparece, já com o endereço oficial para citar.
Ele guarda todas as edições e versões dos PDFs: nada que já foi citado some. Quem manda é sempre a fonte oficial; o Psique é uma cópia de trabalho organizada.

## Acessar o site

- Endereço: **https://psique.kerlonr.com.br**
- Abra no navegador (Chrome, Edge, Firefox). Funciona no celular.
- Você verá a tela **Entrar**. Sem conta, clique em **Criar conta**: informe nome, e-mail, senha (mínimo 10 caracteres), município do Rio Grande do Sul e se você é **estudante** ou **profissional**.
- Os demais perfis (curador, gestor, encarregado, admin) só existem porque um administrador promove a sua conta (veja [Como admin](#como-admin-promover-usuários)).

## Primeiro acesso como administrador

O primeiro administrador é criado automaticamente pelo comando `seed`, com o e-mail e a senha definidos no arquivo `.env` do servidor (variáveis `ADMIN_EMAIL` e `ADMIN_SENHA`).

Para ver essas duas linhas, abra um terminal no seu PC (Git Bash ou PowerShell) e rode:

```bash
ssh 192.168.1.150 'grep ADMIN_ ~/projects/psique/.env'
```

Você deve ver duas linhas, `ADMIN_EMAIL=...` e `ADMIN_SENHA=...`. Use esses valores na tela **Entrar**.

Depois de entrar, o menu à esquerda mostra **Admin**, **Curadoria**, **Painel de uso** e as demais telas.

> Não compartilhe essa senha nem cole o conteúdo do `.env` em chats ou e-mails. Se precisar trocar a senha do admin, peça ajuda: o `seed` só cria o admin se ele ainda não existir, então mudar o `.env` depois não altera uma conta que já existe.

## Usar como psicóloga

### Buscar

1. Clique em **Busca** no menu (ou aperte `/` em qualquer tela).
2. Digite o que procura. Exemplos: `sigilo`, `escuta qualificada`, `matriciamento`.
3. Os resultados vêm **por página**: título da publicação, número da **página do PDF**, número da **página impressa**, e o trecho com a palavra destacada. À esquerda ou acima, a lista mostra em quantas páginas de cada publicação o termo aparece.
4. A busca ignora acentos e maiúsculas: `saude` acha `saúde`.

### Dicas de busca

| Você quer | Digite | Exemplo |
|---|---|---|
| Uma frase exata | entre aspas | `"sigilo profissional"` |
| Excluir uma palavra | `-` antes dela | `sigilo -prontuário` |
| Uma palavra **ou** outra | `or` entre elas | `CRAS or CREAS` |
| Uma lei pelo número | o número, com ou sem ponto | `Lei 10.216` ou `10216` |

As formas `Lei 10.216`, `lei 10216` e `Lei nº 10.216` dão o mesmo resultado. Por padrão a busca olha só a **versão vigente da edição mais recente** de cada obra.

Filtros disponíveis: eixo temático (só classificações confirmadas por um curador), categoria, tipo de documento e fonte.

Atalhos: `/` foca o campo de busca; `Ctrl+K` (ou `⌘K` no Mac) abre a paleta de comandos para ir a qualquer tela ou publicação.

### Abrir no leitor

Clique em um resultado. O **leitor** abre o PDF já na página certa, com o termo destacado.
- `n` vai para a próxima ocorrência e `N` para a anterior.
- O leitor mostra o título, a edição e um selo de vigência; ao abrir uma edição antiga aparece a faixa **edição anterior**, com o caminho para a edição atual.
- No topo aparecem a página do PDF, a página impressa, o link da **fonte oficial** e a data em que a cópia foi conferida.

### Citar em ABNT

Clique em **Citar** (no resultado ou no leitor). O Psique monta a referência pronta com título, edição, ano, **página impressa**, endereço oficial e data de acesso. Copie e cole no seu relatório. Se a página impressa não foi detectada, ele usa a página do PDF.

### Edições e versões anteriores

Para achar texto que só existe na edição antiga (por exemplo, o CAPS de 2013), marque **Incluir edições e versões anteriores** nos filtros. Uma página antiga abre normalmente, com uma faixa **Não vigente** e um atalho para a edição atual. A citação de uma página antiga continua válida.

## Como estudante

O estudante usa tudo da psicóloga, mais as **listas de leitura**:

1. No leitor, clique em **Salvar**. Se você selecionou um pedaço do texto, salva a seleção; sem seleção, salva a página (até 2.000 caracteres).
2. Escolha a **lista** (ou crie uma nova ali mesmo, no próprio balão de salvar) e uma **etiqueta**: `citar`, `rever`, `importante`, `dúvida` ou `ler depois`.
3. Em **Minhas listas** (recolhidas; abra uma para ver os trechos) você filtra por etiqueta, usa **Citar**, revisa os trechos, abre cada um no leitor e apaga o que não quer mais.

**Por que não existe campo para escrever anotações?** Porque o que alguém escreve livremente pode, sem querer, conter o nome de uma pessoa atendida, e o portal não pode guardar esse dado (regra do encarregado de dados). Por isso o trecho salvo é sempre uma cópia do texto da própria publicação, e o único texto que você digita é o **nome da lista** (até 60 caracteres). Esse nome aceita referências normativas (como "Lei 10.216"), mas é recusado se tiver CPF, telefone, e-mail, ou palavras como "paciente", "Sr.", "Sra.", "usuário", "atendido". É uma proteção, não uma garantia: não escreva dados de pessoas no nome da lista.

## Como curador

Menu **Curadoria**, com quatro abas. As sugestões aparecem agrupadas por publicação.

1. **Sugestões da IA**: a inteligência artificial sugere até 3 eixos por publicação. Cada sugestão aparece com selo tracejado "IA". Você **confirma** ou **rejeita** (só vale para sugestões ainda pendentes). Só depois de confirmada ela vira classificação confiável (selo sólido "Curador") e passa a valer nos filtros de eixo. O sistema registra quem revisou e quando. Atalhos nas sugestões: `a` aceita e `r` rejeita.
2. **Eixos**: criar e renomear eixos temáticos e suas descrições (o nome é validado: não pode ficar vazio nem repetido).
3. **Catálogo**: corrigir título, endereço oficial, datas, categorias, número da edição e a **obra** (é aqui que se vincula uma edição à outra: duas publicações com o mesmo código de obra são edições da mesma obra, e a de maior número de edição passa a ser a atual).
4. **Leis pendentes**: leis citadas nas publicações que ainda não estão no acervo, ordenadas por número de páginas que as citam. A Lei nº 10.216/2001 já está no acervo como publicação própria (3 páginas); as demais seguem aqui na fila. Você registra a **situação de vigência** (em vigor, revogada, alterada, não conferida) e a data em que conferiu na fonte oficial.

Uma classificação feita por você mesmo (sem passar pela IA) entra já como "curador, confirmada".

## Como gestora

Menu **Painel de uso**: buscas por dia, termos mais buscados, perfis e municípios. Escolha o período (padrão 30 dias).

Você vê só **números agregados**, nunca quem buscou:
- um **município** com menos de 5 usuários distintos aparece como **Outros** (o mesmo vale para **perfil**);
- um **termo** só entra na lista dos mais buscados se pelo menos 3 pessoas diferentes o buscaram.

Isso é de propósito: em município pequeno, um termo isolado poderia apontar para um caso.

## Como encarregado LGPD

Menu **Privacidade** (exclusivo do perfil encarregado).
- **Consultas registradas**: o registro bruto (quem buscou, quando, o termo), 50 por página. Cada vez que você abre esse registro, o acesso fica gravado.
- **Anonimizar vencidos**: remove o vínculo com o usuário das consultas cujo prazo de guarda (90 dias) venceu. Isso também roda sozinho todo dia às 03:30.
- **Quem acessou dados pessoais**: o log dos seus acessos ao registro bruto.

Cada pessoa pode apagar o próprio histórico em **Conta > Meu histórico de buscas**.

## Como admin: promover usuários

1. Peça para a pessoa **criar a conta** pelo site (ela entra como estudante ou profissional).
2. Entre como admin e abra **Admin**.
3. Na linha dela, troque o **perfil** (curador, gestor, encarregado...) ou desative a conta.
4. Ao mudar o perfil ou desativar, as sessões abertas dessa pessoa são derrubadas: ela precisa entrar de novo.

O admin não consegue rebaixar nem desativar a si mesmo (evita ficar sem administrador).

---

## Operar o servidor

Tudo roda em Docker no servidor `192.168.1.150`, usuário `server`, pasta `~/projects/psique`. Os comandos abaixo, salvo quando disserem "no PC", você roda **dentro do servidor**. Para entrar:

```bash
ssh 192.168.1.150
cd ~/projects/psique
```

Ou rode direto do PC, sem entrar: `ssh 192.168.1.150 'cd ~/projects/psique && COMANDO'`.

### Ver se está no ar

```bash
docker compose ps -a
```
Você deve ver os serviços `db`, `api`, `web`, `tunnel` e `backup` com estado `Up` (e `healthy` onde houver). O `migrate` aparece como `Exited (0)`: é normal, ele só roda uma vez ao subir.

Teste de fumaça (no PC ou no servidor):
```bash
bash scripts/smoke.sh
```
Deve terminar com `SMOKE OK`. Ele checa a API, a página inicial e se a busca sem login é bloqueada.

### Ver os logs

```bash
docker compose logs --tail 100 api      # últimas 100 linhas da API
docker compose logs -f api              # acompanhar ao vivo (Ctrl+C sai)
docker compose logs --tail 50 web tunnel db
```

### Reiniciar

```bash
docker compose restart api              # só a API
docker compose up -d                    # sobe o que estiver parado
docker compose restart                  # tudo
```

### Atualizar depois de mudar código

No **PC**, na pasta do projeto, usando o Git Bash:

```bash
bash scripts/deploy.sh
```

O que faz: envia o código para o servidor (sem PDFs, sem `.env`), reconstrói as imagens, sobe os serviços e roda o `smoke.sh`. Termina com `SMOKE OK`. As migrações do banco rodam sozinhas ao subir.

### Adicionar um PDF novo

1. Copie o PDF para a pasta de PDFs do servidor (no PC):
   ```bash
   scp "MEU ARQUIVO.pdf" 192.168.1.150:projects/psique/dados/acervo/
   ```
2. Acrescente uma entrada em `dados/catalogo.yaml` (no PC), copiando o formato das existentes: `arquivo` (nome exato do PDF), `titulo`, `tipo`, `fonte`, `url_oficial`, `data_site`, `data_obra`, `categorias`, `obra` e `edicao`. Duas edições da mesma obra usam o mesmo texto em `obra` e números de `edicao` diferentes.
3. Envie o catálogo: `bash scripts/deploy.sh` (ou só `bash scripts/sync.sh`).
4. No servidor, rode a ingestão:
   ```bash
   docker compose run --rm cli python -m app.ingest.cli ingest /pdfs
   ```
   Saída esperada, algo como `1 novos, 0 versões, 41 pulados, 0.4s`. Se aparecer `sem entrada no catálogo: ...`, o nome do PDF não bate com o `arquivo` do catálogo. Se aparecer `FALHAS`, o PDF está corrompido ou protegido (os demais foram ingeridos).

A ingestão é segura para repetir: PDFs já conhecidos (mesmo conteúdo) são pulados. Cada PDF é guardado em `dados/versoes/<sha256>.pdf`, um arquivo por conteúdo, que nunca é sobrescrito.

### Nova versão de um PDF já existente

Quando o CREPOP corrige um PDF e você quer guardar a versão nova sem perder a antiga:

1. Copie o PDF novo para `~/projects/psique/dados/acervo/` (pode manter o mesmo nome).
2. Rode `docker compose run --rm cli python -m app.ingest.cli ingest /pdfs`. O resultado mostra `1 versões`. A versão nova passa a ser a vigente; a antiga fica marcada como não vigente.

A versão antiga **continua consultável**: o texto aparece com **Incluir edições e versões anteriores** e o botão do PDF dela abre o arquivo antigo, porque cada versão tem o seu próprio arquivo em `dados/versoes/` (o nome é o código do conteúdo, então nada é sobrescrito).

PDFs ingeridos antes dessa mudança ainda estão na pasta antiga. Para copiá-los para o formato novo (seguro repetir):
```bash
docker compose run --rm cli python -m app.ingest.cli migrar-arquivos
```

Se for uma **nova edição** (publicação separada no site do CREPOP), trate como PDF novo e vincule as duas pela mesma `obra` e `edicao` diferente no catálogo.

### Rodar as sugestões da IA

Pede ao modelo local (Ollama, `qwen2.5:3b`, no próprio servidor) até 3 eixos para cada publicação ainda sem classificação confirmada:

```bash
docker compose run --rm cli python -m app.ingest.cli sugerir-eixos
```
Vai imprimindo uma linha por publicação e termina com um resumo (`publicacoes`, `sugestoes`, `falhas`). As sugestões aparecem na aba **Sugestões da IA** da Curadoria. Atenção: o servidor não tem GPU e leva cerca de 2 a 3 minutos por publicação (a carga de 41 publicações pode passar de uma hora). A IA usa só 2 threads e descarrega o modelo da memória 30 s depois de usar, para não pesar no servidor. Hoje há **71 sugestões da IA em 28 publicações**. Deixe rodando em segundo plano com `nohup ... > /tmp/eixos.log 2>&1 &` ou use `screen`. Se `falhas` for alto, o Ollama está parado ou lento.

Outros comandos do mesmo programa:
```bash
docker compose run --rm cli python -m app.ingest.cli seed          # cria admin, eixos, municípios, fontes (repetir é seguro)
docker compose run --rm cli python -m app.ingest.cli trazer-lei 10216   # traz a Lei 10.216 do Planalto (já feito: publicação 42, 3 páginas)
```

### Vigia do servidor (proteção contra sobrecarga)

O servidor tem outros aplicativos, então o Psique tem um "vigia": um script que roda a cada minuto e anota a carga da máquina. Se a carga ficar alta por 3 minutos seguidos, ele **pausa** só os trabalhos pesados do Psique (ingestão e sugestões da IA); quando a carga baixa, ele **retoma**. Ele nunca mexe nos outros aplicativos. Além disso, cada serviço do `docker-compose.yml` tem limite de CPU (`cpus`) e de memória (`mem_limit`).

Instalar (uma vez só, no servidor): `bash ~/projects/psique/ops/instalar-vigia.sh`

Ver o que ele anotou:
```bash
tail -20 ~/projects/psique/logs/vigia.log
```
Cada linha mostra a hora, a carga, a memória livre e o processo mais pesado.

Desligar: rode `crontab -e`, apague a linha que menciona `vigia.sh`, salve e saia. (Se algum trabalho ficou pausado, `docker unpause <nome>` o retoma.)

### Rodar os testes

```bash
docker compose run --rm cli python -m pytest -q
```
Deve terminar com `N passed` e nenhuma falha (na última execução: `87 passed`).

### Backup e restauração

O serviço `backup` faz um `pg_dump` por dia e guarda em `~/projects/psique/backups` os últimos **14 dias** (arquivos `psique-AAAAMMDD-HHMM.dump`).

Ver os backups:
```bash
ls -lh ~/projects/psique/backups
```

Backup manual agora:
```bash
docker compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > backups/manual-$(date +%Y%m%d-%H%M).dump
```

**Restaurar** (substitui os dados atuais pelos do backup; faça só se for preciso):

```bash
cd ~/projects/psique
docker compose stop api web
docker compose exec -T db sh -c 'pg_restore --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < backups/psique-AAAAMMDD-HHMM.dump
docker compose start api web
bash scripts/smoke.sh
```
Troque `psique-AAAAMMDD-HHMM.dump` pelo arquivo escolhido. O `pg_restore` pode imprimir avisos sobre objetos que "não existem" ao apagar (por causa do `--if-exists`): são normais. Erros reais terminam em `errors ignored on restore: N`; se N for 0, está tudo certo.

Copiar um backup para o seu PC (guarde uma cópia fora do servidor de vez em quando):
```bash
scp 192.168.1.150:projects/psique/backups/psique-AAAAMMDD-HHMM.dump .
```

### Se o site cair

Siga em ordem e pare quando voltar:

1. **O servidor responde?** `ssh 192.168.1.150` não entra: problema de rede ou servidor desligado. Nada do Psique pode ser feito antes disso.
2. **Os containers estão de pé?** `docker compose ps -a`. Se algum está `Exited` ou `unhealthy`, vá ao passo 3. Se nenhum aparece, rode `docker compose up -d`.
3. **O PDF não abre no leitor (tela em branco)?** Force o recarregamento da página com **Ctrl+Shift+R**; o navegador pode ter guardado o leitor antigo.
4. **Veja o erro:** `docker compose logs --tail 100 api` (e depois `db`, `web`, `tunnel`).
5. **Reinicie o que falhou:** `docker compose restart api` (ou `web`, `tunnel`).
6. **Só o endereço público não abre, mas o servidor está bem?** Teste localmente: `curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8098/`. Se der `200`, o problema está no túnel: `docker compose logs --tail 50 tunnel` e `docker compose restart tunnel`.
7. **Erro de banco** (a API fala em conexão recusada ou `db` não saudável): `docker compose logs --tail 100 db`. Se o disco estiver cheio, `df -h`. Reinicie com `docker compose restart db` e depois `docker compose restart api`.
8. **Depois de um deploy tudo quebrou:** leia o log da API; se for o código novo, volte ao commit anterior no PC e rode `bash scripts/deploy.sh` de novo.
9. **Dados perdidos ou corrompidos:** restaure o último backup (seção acima).
10. **Rode `bash scripts/smoke.sh`** para confirmar que voltou (`SMOKE OK`).

## Perguntas frequentes

**Esqueci minha senha.** Não há recuperação automática por e-mail. Peça a um administrador; hoje a troca é feita por quem opera o servidor.

**A busca não acha algo que eu sei que está no PDF.** O texto foi extraído do PDF; 134 páginas (de 5.683) não têm texto extraível, como o PDF escaneado do CAPS 2022. Tente variar a palavra, e marque **Incluir edições e versões anteriores**.

**Por que a página impressa e a página do PDF são diferentes?** O PDF conta a capa e as páginas iniciais; o número impresso é o do rodapé. Para citar use a **impressa**; para navegar no arquivo, a do PDF. Em 3,7% das páginas com texto a leitura automática não detectou o número impresso: o Psique mostra só a do PDF.

**Posso enviar um PDF pelo site?** Não. A entrada de PDFs é por comando no servidor, para a curadoria ter controle.

**Quem vê o que eu busquei?** Seu histórico fica ligado a você por 90 dias; depois é anonimizado automaticamente. A gestora vê só agregados. O encarregado de dados vê o registro bruto, e cada acesso dele fica registrado. Você pode apagar o seu em **Conta**.

**A sessão caiu sozinha.** A sessão dura 12 horas. Também cai se um admin muda o seu perfil.

## Glossário

- **Docker**: programa que roda cada parte do sistema em uma "caixa" isolada, igual em qualquer computador.
- **Container**: uma dessas caixas (o banco, a API, o site...).
- **Compose** (`docker compose`): o comando que liga e desliga todos os containers de uma vez, seguindo o arquivo `docker-compose.yml`.
- **Túnel (Cloudflare)**: um canal seguro que publica o site na internet sem abrir portas no servidor.
- **Migração**: um script que cria ou altera as tabelas do banco. Roda sozinho ao subir o sistema.
- **Ingestão**: ler os PDFs, extrair o texto de cada página e gravar no banco.
- **FTS** (Full-Text Search): a busca por texto completo do PostgreSQL, que entende português (ignora acentos, trata plurais).
- **Vigente**: a versão do arquivo (ou a edição) que vale hoje. As antigas ficam guardadas como "não vigente".
- **Eixo temático**: tema de classificação definido pela curadoria (por exemplo, "Violências").
- **LGPD**: Lei Geral de Proteção de Dados; por isso as buscas são anonimizadas após 90 dias.
- **ABNT**: padrão brasileiro de citação de referências.
