"""Create the database named in DATABASE_URL if it is missing: python -m app.create_db"""
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from .core.config import settings
from .core.db import engine as app_engine


def main():
    url = make_url(settings.database_url)
    engine = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        if conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}):
            print(f"Database {url.database} already exists.")
        else:
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
            print(f"Database {url.database} created.")
    with app_engine.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{settings.db_schema}"'))
    print(f"Schema {settings.db_schema} is ready.")


if __name__ == "__main__":
    main()
