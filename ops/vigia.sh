#!/usr/bin/env bash
# Vigia do servidor: roda a cada minuto pelo crontab do usuÃ¡rio "server".
# - Registra carga, memÃ³ria e o processo mais pesado em ~/projects/psique/logs/vigia.log
# - Se a carga ficar alta por 3 minutos seguidos, PAUSA os jobs pesados do Psique
#   (containers "psique-cli-run-*": ingestÃ£o, sugestÃµes da IA). Nunca mexe nos outros apps.
# - Quando a carga cai, retoma os jobs pausados.
# Limites ajustÃ¡veis por variÃ¡vel de ambiente no crontab.
set -uo pipefail
NUCLEOS=$(nproc)
ALTA=${VIGIA_ALTA:-$(( NUCLEOS * 85 / 100 ))}   # carga 1 min acima disso = alta (6 nÃºcleos -> 5)
BAIXA=${VIGIA_BAIXA:-$(( NUCLEOS / 2 ))}         # abaixo disso = pode retomar
DIR="$HOME/projects/psique/logs"; mkdir -p "$DIR"
LOG="$DIR/vigia.log"; ESTADO="$DIR/vigia.estado"
exec 9>"$DIR/vigia.lock"; flock -n 9 || exit 0   # não roda sobreposto

carga=$(cut -d' ' -f1 /proc/loadavg)
livre=$(awk '/MemAvailable/{printf "%d", $2/1024}' /proc/meminfo)
# CPU instantânea (o %cpu do ps é a média da vida inteira do processo)
topo=$(top -bn1 -o %CPU | awk 'NR==8{print $12" "$9"%"}')
alta=$(awk -v c="$carga" -v l="$ALTA" 'BEGIN{print (c>l)?1:0}')
baixa=$(awk -v c="$carga" -v l="$BAIXA" 'BEGIN{print (c<l)?1:0}')
seguidas=$(cat "$ESTADO" 2>/dev/null || echo 0)
[ "$alta" = 1 ] && seguidas=$((seguidas+1)) || seguidas=0
echo "$seguidas" > "$ESTADO"

agora=$(date '+%F %T')
echo "$agora carga=$carga livre=${livre}MB topo=$topo seguidas=$seguidas" >> "$LOG"

jobs_rodando=$(docker ps --filter name=psique-cli-run --filter status=running --format '{{.Names}}')
jobs_pausados=$(docker ps --filter name=psique-cli-run --filter status=paused --format '{{.Names}}')

if [ "$seguidas" -ge 3 ] && [ -n "$jobs_rodando" ]; then
  for c in $jobs_rodando; do docker pause "$c" >/dev/null && echo "$agora PAUSADO $c (carga $carga por 3 min)" >> "$LOG"; done
elif [ "$baixa" = 1 ] && [ -n "$jobs_pausados" ]; then
  for c in $jobs_pausados; do docker unpause "$c" >/dev/null && echo "$agora RETOMADO $c (carga $carga)" >> "$LOG"; done
fi
[ "$seguidas" -ge 3 ] && [ -z "$jobs_rodando" ] && [ $((seguidas % 10)) = 3 ] && \
  echo "$agora ALERTA carga alta sem job do Psique; processo mais pesado: $topo" >> "$LOG"

# mantÃ©m o log pequeno (Ãºltimas 5000 linhas, ~3,5 dias)
[ "$(wc -l < "$LOG")" -gt 6000 ] && tail -n 5000 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
exit 0
