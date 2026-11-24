#!/usr/bin/env bash
# Instala o vigia no crontab do usuário (não precisa de sudo). Rodar no servidor, uma vez:
#   bash ~/projects/psique/ops/instalar-vigia.sh
set -euo pipefail
LINHA="* * * * * bash \$HOME/projects/psique/ops/vigia.sh"
( crontab -l 2>/dev/null | grep -v 'psique/ops/vigia.sh' || true; echo "$LINHA" ) | crontab -
echo "vigia instalado. Ver: tail -f ~/projects/psique/logs/vigia.log"
