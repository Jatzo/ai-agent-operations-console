@echo off
title AI agent operations console
if "%~1"=="" (
  python "%~dp0demo.py"
) else (
  python "%~dp0serve_dashboard.py" %*
)
if errorlevel 1 echo The server stopped with an error. Read the message above.
pause
