#!/usr/bin/env bash
# Prepara o ambiente, sobe os serviços e executa a detecção. Aceita as opções do main.py.
set -eu

pasta=$(cd "$(dirname "$0")" && pwd)
if [ ! -f "$pasta/.venv/instalado.txt" ]; then
    echo 'Primeira execução: instalando as dependências…'
    python3 -m venv "$pasta/.venv"
    "$pasta/.venv/bin/pip" install -q -r "$pasta/requirements.txt"
    echo ok > "$pasta/.venv/instalado.txt"
fi
docker compose -f "$pasta/../applications/compose.yaml" up -d
echo 'Painel: http://localhost:1880/painel/'
exec "$pasta/.venv/bin/python" "$pasta/main.py" "$@"
