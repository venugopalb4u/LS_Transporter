# LS Port API image (as LS Stocks: GitHub builds it, Azure Container Apps runs it)
FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 ENV=production
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN useradd --create-home app
USER app
EXPOSE 8000
# Bring the database up to date, then start. Azure's ingress passes the caller's address (TRUST_PROXY)
CMD ["sh", "-c", "python -m app.prepare && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
