#!/usr/bin/env bash

set -e

cd "$(dirname "$0")/.."

source .venv/Scripts/activate

unset API_PREFIX

echo "======================================"
echo "       NexoAI Hub - Testing"
echo "======================================"

echo ""
echo "[1/4] Analizando codigo..."
python -m ruff check .

echo ""
echo "[2/4] Verificando formato..."
python -m ruff format --check .

echo ""
echo "[3/4] Ejecutando pruebas..."
python -m pytest -v

echo ""
echo "[4/4] Verificando dependencias..."
python -m pip check

echo ""
echo "======================================"
echo " Todas las verificaciones completadas"
echo "======================================"