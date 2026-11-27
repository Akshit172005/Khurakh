# Khurakh on an Oracle Cloud "Always Free" server (works on ARM and x86).
# Built on the server from the repo checkout by docker-compose.yml:
#   docker compose -f deploy/oracle/docker-compose.yml up -d --build

FROM python:3.12-slim

RUN useradd -m -u 1000 app
USER app
ENV HOME=/home/app \
    PATH=/home/app/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    ENABLE_DOCS=0 \
    FORWARDED_ALLOW_IPS=*
WORKDIR /home/app

# 1. Packages (cached until requirements.txt changes). Strip photos are read
#    in the browser, so no OCR model or PyTorch is installed.
COPY --chown=app requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --user -r /tmp/requirements.txt

# 2. The app and only the data it loads (no .env: secrets come from the
#    server's backend/.env at run time, see docker-compose.yml).
COPY --chown=app backend /home/app/khurakh/backend
COPY --chown=app frontend /home/app/khurakh/frontend
COPY --chown=app datasets/medicines.csv.gz datasets/places.csv datasets/pharmacies.csv /home/app/khurakh/datasets/

WORKDIR /home/app/khurakh/backend
EXPOSE 8000
# Only Caddy can reach this port (it isn't published), so trusting the
# proxy headers is safe: Caddy sets X-Forwarded-For to the real visitor.
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
