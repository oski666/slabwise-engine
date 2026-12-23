@echo off
setlocal
set "input=%~1"
if not defined input set "input=%~dp0data\raw\sales_all.csv"
if not exist "%input%" (
  echo Trascina il CSV delle vendite sul file verifica-stampe.bat.
  pause
  exit /b 2
)
set "report=%TEMP%\slabwise-stampe-%RANDOM%-%RANDOM%.jsonl"
py -3 "%~dp0scripts\review_prints.py" "%input%" "%report%"
if errorlevel 1 (
  echo Controllo non completato. Ignora eventuali risultati parziali.
  pause
  exit /b 1
)
echo Copia privata: "%report%"
pause
