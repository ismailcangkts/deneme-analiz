# Production Deployment Guide

## 1. Prerequisites
- Server (Ubuntu/Debian or similar Linux)
- Python 3.11+
- PostgreSQL
- RabbitMQ & Redis (optional, RabbitMQ used in code)
- MinIO (or AWS S3)
- Nginx & Supervisor

## 2. Environment Variables (.env)
Ensure your `.env` file on the server contains production values:
```env
DEBUG=False
SECRET_KEY=very-secure-random-key
ALLOWED_HOSTS=yourdomain.com,1.2.3.4
DATABASE_URL=postgres://user:pass@localhost:5432/dbname
CELERY_BROKER_URL=amqp://guest:guest@localhost:5672//
MINIO_ENDPOINT=http://minio:9000
MINIO_ACCESS_KEY=...
MINIO_SECRET_KEY=...
OPENAI_API_KEY=sk-...
LLM_PROVIDER=openai
```

## 3. Database
Enable `pgvector` extension in PostgreSQL:
```sql
CREATE EXTENSION vector;
```

Run migrations:
```bash
python manage.py migrate
python manage.py collectstatic
```

## 4. Gunicorn (App Server)
Install gunicorn:
```bash
pip install gunicorn
```
Run:
```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

## 5. Celery Worker (Task Queue)
Use `supervisor` or `systemd` to keep it running.
Command:
```bash
celery -A config worker --loglevel=info
```

## 6. Nginx (Reverse Proxy)
Sample config `/etc/nginx/sites-available/deneme-analiz`:

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location /static/ {
        alias /path/to/project/staticfiles/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 7. Audit Logs
Check `AuditLog` table in Django Admin for critical actions like report generation or data modification.
