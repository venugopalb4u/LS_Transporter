@echo off
cd /d "%~dp0backend"
if not exist .venv\Scripts\python.exe (
  echo Creating the Python environment...
  python -m venv .venv || goto :end
)
.venv\Scripts\pip install -q -r requirements.txt || goto :end
.venv\Scripts\python -m app.create_env || goto :end
.venv\Scripts\python -m app.create_db || (
  echo.
  echo If the message above says "password authentication failed", run set-db-password.cmd, then run this file again.
  goto :end
)
.venv\Scripts\alembic upgrade head || goto :end
echo.
echo Create the admin login (yours):
.venv\Scripts\python -m app.create_admin
echo.
set /p DEMO=Add demo vehicles and users for trying things out (y/n)? 
if /i "%DEMO%"=="y" (.venv\Scripts\python -m app.seed demo) else (.venv\Scripts\python -m app.seed)
:end
pause
