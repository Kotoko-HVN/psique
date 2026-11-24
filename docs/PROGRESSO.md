# Progresso do Psique

Arquivo de retomada: diz onde o trabalho parou. Atualizado ao fim de cada tarefa.
Plano: `docs/superpowers/plans/2026-11-24-psique.md` · Design: `docs/superpowers/specs/2026-11-24-psique-design.md`

## Estado (24/11/2026 ~07:50) — CONCLUÍDO

Todas as 15 tarefas do plano feitas e publicadas em https://psique.kerlonr.com.br.

- 91 testes automatizados passando no servidor; smoke OK.
- Busca: p95 126 ms (requisito: 2 s). 41 publicações + Lei 10.216 (42), 5.683 páginas.
- IA: 111 sugestões de eixos em 42 publicações aguardando revisão do curador.
- Duas rodadas de teste de UX (desktop e celular) com correções aplicadas.
- Revisão final: 1 crítico e 4 importantes corrigidos; restauração de backup ensaiada.
- Servidor: limites de CPU/RAM por container e vigia de carga (ops/vigia.sh) no crontab.
- Limpeza feita no PC e no servidor; contas de teste removidas.

## Pendências conhecidas (não bloqueiam o uso)

- Minors da revisão final não implementados (lista no fim de docs/08-testes.md ou abaixo):
  owner do banco é superusuário do container; piso mínimo de carga no vigia; botão "Desfazer" na curadoria;
  razão da IA nas sugestões; agrupar edições na busca; limpar cabeçalho de página nos trechos.
- Categorias do site CREPOP: 13 publicações com categoria a conferir (`conferir: true` em dados/catalogo.yaml).
- Demais leis citadas (181) ficam na fila "Leis pendentes" da curadoria.

## Próximo passo

Nada obrigatório. Para mudar algo: ver docs/00-COMO-USAR.md (seção "Operar o servidor").

## Como verificar

- Site: `bash scripts/smoke.sh`
- Testes: `ssh 192.168.1.150 'cd ~/projects/psique && docker compose run --rm cli python -m pytest -q'`
- Carga do servidor: `ssh 192.168.1.150 'tail ~/projects/psique/logs/vigia.log'`

- Servidor: `ssh 192.168.1.150 'cd ~/projects/psique && docker compose ps'`
