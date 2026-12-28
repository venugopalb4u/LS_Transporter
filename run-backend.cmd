@echo off
cd /d "%~dp0backend"
.venv\Scripts\alembic upgrade head || exit /b 1
.venv\Scripts\uvicorn app.main:app --reload --port 8400
