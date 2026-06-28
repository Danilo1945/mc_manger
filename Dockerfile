FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc6-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /data /backups /app/staticfiles /app/media/avatars
RUN chmod +x entrypoint.sh

EXPOSE 8000

ENV DJANGO_SECRET_KEY=change-this-secret-key-in-production
ENV DJANGO_DEBUG=False
ENV DJANGO_ALLOWED_HOSTS=*

CMD ["./entrypoint.sh"]
