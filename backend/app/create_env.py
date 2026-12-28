"""Write backend/.env if it is missing: asks for the PostgreSQL password, makes a random JWT secret. python -m app.create_env [reset]"""
import secrets
import sys
from getpass import getpass
from pathlib import Path
from urllib.parse import quote

ENV = Path(__file__).resolve().parents[1] / ".env"


def main():
    if ENV.exists() and "reset" not in sys.argv:
        print(".env already exists.")
        return
    secret = None
    if ENV.exists():  # keep the secret so signed-in users stay signed in
        secret = next((line.split("=", 1)[1] for line in ENV.read_text().splitlines() if line.startswith("JWT_SECRET=")), None)
    password = getpass("PostgreSQL password for user 'postgres': ")
    if not password:
        sys.exit("A password is needed.")
    ENV.write_text(
        f"DATABASE_URL=postgresql+psycopg://postgres:{quote(password, safe='')}@localhost:5432/LS_PORT\n"
        f"JWT_SECRET={secret or secrets.token_urlsafe(48)}\nCORS_ORIGINS=http://localhost:5210\n")
    print(f"Created {ENV}")


if __name__ == "__main__":
    main()
