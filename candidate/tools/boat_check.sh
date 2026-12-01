#!/usr/bin/env bash
set -euo pipefail
hermes --version
runtime=$(find "$HOME/.hermes/installs" -path '*/venv/bin/hermes' -type f | sort | sed -n '1p')
test -x "$runtime"
export PATH="$(dirname "$runtime"):$PATH"
python3 tools/refresh_stock.py
mkdir -p "$HOME/qualification-repo"
cp -a . "$HOME/qualification-repo/"
cd "$HOME/qualification-repo"
git init -qb qualification
git add .
git -c user.name=Qualification -c user.email=qualification@example.com commit -qm 'Qualification snapshot'
python3 tests/integration.py --source "file://$PWD" --ref "$(git rev-parse HEAD)"
hermes desktop --help
