#!/usr/bin/env bash

set -e

cd "$(dirname "$0")/.."

echo "======================================"
echo "          NexoAI Hub v0.3.0"
echo "======================================"

if [ ! -f ".venv/Scripts/activate" ]; then
    echo "ERROR: No se encontro el entorno virtual."
    exit 1
fi

source .venv/Scripts/activate

unset API_PREFIX

echo "Entorno virtual activado."
echo "Version de Python:"

python --version

echo ""
echo "Iniciando servidor..."
echo "API: http://127.0.0.1:8000"
echo "Swagger: http://127.0.0.1:8000/docs"
echo ""

python -m uvicorn backend.main:app \
    --reload \
    --host 127.0.0.1 \
    --port 8000