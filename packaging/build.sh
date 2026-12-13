#!/usr/bin/env bash
# Compila el inventario para Linux o macOS con PyInstaller.
#
# Uso: packaging/build.sh
# Requiere el .venv del proyecto (ver README).
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -x ".venv/bin/python" ]; then
    echo "No encuentro .venv. Creálo con: python3 -m venv .venv" >&2
    exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate
pip install -r requirements-dev.txt

rm -rf build dist
pyinstaller --noconfirm --clean packaging/stock86.spec

echo
echo "Listo. El ejecutable quedó en dist/:"
echo "  Linux: dist/Stock86/Stock86"
echo "  macOS: dist/Stock86.app"
