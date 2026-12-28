"""Run before the API starts on a server: makes the schema, brings the tables up to date and adds the vehicle types.
Safe to run every time: python -m app.prepare"""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from . import seed
from .core.config import settings
from .core.db import engine


def main():
    with engine.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{settings.db_schema}"'))
    command.upgrade(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head")
    seed.main()


if __name__ == "__main__":
    main()
