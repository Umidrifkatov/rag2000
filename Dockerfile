FROM python:3.11-slim

WORKDIR /app

# Системные зависимости (psycopg2, sentence-transformers)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Python зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Предзагружаем embedding-модель прямо в образ (чтобы не качать при каждом запуске)
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-base')"

# Копируем проект
COPY . .

# Создаём нужные директории
RUN mkdir -p logs staticfiles

# Собираем статику
RUN python manage.py collectstatic --noinput

EXPOSE 8000

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
