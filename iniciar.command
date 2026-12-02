#!/bin/bash
# Mac: dois cliques neste arquivo. Linux: rode ./iniciar.command no terminal.
cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
  echo "Não encontrei o Python. Instale em https://www.python.org/downloads/ e tente de novo."
  read -r -p "Aperte Enter para fechar."
  exit 1
fi

if [ ! -x .venv/bin/python ]; then
  echo "Preparando tudo pela primeira vez, aguarde..."
  python3 -m venv .venv || exit 1
fi
if [ ! -f .venv/instalado.txt ]; then
  .venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt || exit 1
  echo ok > .venv/instalado.txt
fi

.venv/bin/python main.py
