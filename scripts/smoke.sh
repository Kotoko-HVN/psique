#!/usr/bin/env bash
# Teste rápido de fumaça: o site e a API respondem? Uso: bash scripts/smoke.sh [url]
set -uo pipefail
BASE="${1:-https://psique.kerlonr.com.br}"
falhas=0
checa() { # descrição, esperado, código obtido
  if [ "$3" = "$2" ]; then echo "ok   $1 ($3)"; else echo "FALHA $1: esperado $2, veio $3"; falhas=$((falhas+1)); fi
}
checa "API /api/saude"            200 "$(curl -s -o /dev/null -w '%{http_code}' "$BASE/api/saude")"
checa "página inicial"            200 "$(curl -s -o /dev/null -w '%{http_code}' "$BASE/")"
checa "busca sem login bloqueada" 401 "$(curl -s -o /dev/null -w '%{http_code}' "$BASE/api/busca?q=sigilo")"
curl -s "$BASE/" | grep -q "<title>Psique" && echo "ok   título Psique" || { echo "FALHA título"; falhas=$((falhas+1)); }
[ "$falhas" = 0 ] && echo "SMOKE OK" || { echo "SMOKE FALHOU ($falhas)"; exit 1; }
