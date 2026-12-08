#!/usr/bin/env bash
# Envia o código do PC para o servidor (não há rsync no Windows; vai por tar + ssh).
# Não envia: .git, node_modules, dist, PDFs, .env.
set -euo pipefail
cd "$(dirname "$0")/.."
SERVIDOR="${SERVIDOR:-192.168.1.150}"
tar --exclude=./.git --exclude=node_modules --exclude=./dados/acervo --exclude=./dados/versoes --exclude=./backups \n    --exclude=./deploy/tunnel.json --exclude=dist \
    --exclude=./.env --exclude=__pycache__ --exclude=./.superpowers --exclude=.pytest_cache \
    -czf - . | ssh "$SERVIDOR" 'mkdir -p ~/projects/psique && cd ~/projects/psique && tar xzf - 2>/dev/null'
echo "código sincronizado em $SERVIDOR:~/projects/psique"
