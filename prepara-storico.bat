@echo off
setlocal
set "GIT_TERMINAL_PROMPT=0"
set "GCM_INTERACTIVE=never"
py -3 "%~dp0scripts\prepare_history.py"
set "result=%errorlevel%"
pause
exit /b %result%
