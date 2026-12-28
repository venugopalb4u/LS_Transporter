@echo off
cd /d "%~dp0backend"
.venv\Scripts\python -m app.create_env reset
pause
