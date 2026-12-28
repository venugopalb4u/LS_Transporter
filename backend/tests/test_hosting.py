from app.core.config import Settings


def test_neon_address_is_accepted_as_shown():
    pooled = "postgresql://me:pw@ep-cool-name-123-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require"
    assert Settings(database_url=pooled).database_url == \
        "postgresql+psycopg://me:pw@ep-cool-name-123.ap-southeast-1.aws.neon.tech/neondb?sslmode=require"
    local = "postgresql+psycopg://postgres:a-pooler@localhost:5432/LS_PORT"
    assert Settings(database_url=local).database_url == local
