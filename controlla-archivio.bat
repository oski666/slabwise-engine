@echo off
setlocal
py -3 "%~dp0scripts\scan_print_archive.py"
set "result=%errorlevel%"
pause
exit /b %result%
