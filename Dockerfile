FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TUTOR_DB=/data/tutor.db

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=120 \
    -i https://pypi.tuna.tsinghua.edu.cn/simple \
    -r requirements.txt

COPY tutor ./tutor
COPY data ./data
COPY scripts/init_postgres.sql ./scripts/init_postgres.sql
COPY api_smoke_test.py smoke_test.py ./

RUN mkdir -p /data

EXPOSE 8000

CMD ["uvicorn", "tutor.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
