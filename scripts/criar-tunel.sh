#!/usr/bin/env bash
# Roda UMA vez, no servidor, para criar o túnel Cloudflare e o DNS do Psique.
# Precisa de ~/.cloudflared/cert.pem (login já feito com "cloudflared tunnel login").
set -euo pipefail
cd "$(dirname "$0")/.."
NOME=psique
HOST=psique.kerlonr.com.br
cloudflared tunnel list | awk '{print $2}' | grep -qx "$NOME" || cloudflared tunnel create "$NOME"
ID=$(cloudflared tunnel list | awk -v n="$NOME" '$2==n{print $1}')
cp ~/.cloudflared/"$ID".json deploy/tunnel.json && chmod 600 deploy/tunnel.json
cloudflared tunnel route dns "$NOME" "$HOST"
sed -i "s/^tunnel: .*/tunnel: $ID/" deploy/cloudflared.yml
echo "túnel $NOME ($ID) -> $HOST pronto. Suba com: docker compose up -d tunnel"
