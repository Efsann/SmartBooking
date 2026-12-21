FROM python:3.13.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv/smartbooking
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN groupadd --gid 10001 smartbooking && useradd --uid 10001 --gid 10001 --no-create-home smartbooking
COPY alembic.ini .
COPY migrations ./migrations
COPY app ./app
COPY runtime-grants.sql .
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers","--limit-concurrency","64"]
