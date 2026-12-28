from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

# All tables live in settings.db_schema
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=240,  # Neon suspends an idle database and drops its connections
    connect_args={"options": f"-csearch_path={settings.db_schema}"},
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s",
        "pk": "pk_%(table_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
    })


def get_db():
    with SessionLocal() as db:
        yield db
