#!/usr/bin/env bash
# Publica a versão atual do PC no servidor: envia o código, reconstrói e testa.
# Uso (no PC, Git Bash, na pasta do projeto): bash scripts/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."
SERVIDOR="${SERVIDOR:-192.168.1.150}"
bash scripts/sync.sh
ssh "$SERVIDOR" 'cd ~/projects/psique && docker compose up -d --build && docker compose ps --format "{{.Service}}: {{.Status}}"'
sleep 5
bash scripts/smoke.sh
