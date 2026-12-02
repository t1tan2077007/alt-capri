@echo off
chcp 65001 >nul
title Capri e Alt
cd /d "%~dp0"

rem Procura o Python instalado
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY (where python >nul 2>nul && set PY=python)
if not defined PY (
  echo.
  echo Nao encontrei o Python neste computador.
  echo Instale em https://www.python.org/downloads/ marcando "Add Python to PATH"
  echo e depois de dois cliques neste arquivo de novo.
  echo.
  pause
  exit /b 1
)

rem Primeira vez: prepara o ambiente (demora 1 ou 2 minutos, so acontece uma vez)
if not exist ".venv\Scripts\python.exe" (
  echo Preparando tudo pela primeira vez, aguarde...
  %PY% -m venv .venv || goto erro
)
if not exist ".venv\instalado.txt" (
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt || goto erro
  echo ok> ".venv\instalado.txt"
)

".venv\Scripts\python.exe" main.py
echo.
pause
exit /b 0

:erro
echo.
echo Algo deu errado na preparacao. Confira sua internet e tente de novo.
pause
exit /b 1
