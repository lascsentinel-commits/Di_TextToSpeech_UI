#!/usr/bin/env bash
# ==============================================================================
# Lanzador del Estudio Web de Texto a Voz Di
# ==============================================================================

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${1:-38090}"

echo "=========================================================="
echo " 🎙️ Iniciando Di Speech Studio (Texto a Voz)"
echo " 🔗 URL: http://127.0.0.1:${PORT}"
echo "=========================================================="

python3 "$DIR/server.py"
