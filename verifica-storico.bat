@echo off
setlocal
if "%~2"=="" (
  echo Uso: verifica-storico.bat "percorso\todo.json" "percorso\vendite.json"
  exit /b 2
)
py -3 "%~dp0scripts\preview_history.py" "%~f1" "%~f2"
set "result=%errorlevel%"
pause
exit /b %result%
