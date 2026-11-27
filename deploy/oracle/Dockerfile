# Khurakh on an Oracle Cloud "Always Free" server (works on ARM and x86).
# Built on the server from the repo checkout by docker-compose.yml:
#   docker compose -f deploy/oracle/docker-compose.yml up -d --build

FROM python:3.12-slim

# OpenCV (used by EasyOCR) needs these system libraries.
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 app
USER app
ENV HOME=/home/app \
    PATH=/home/app/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    ENABLE_DOCS=0 \
    FORWARDED_ALLOW_IPS=*
WORKDIR /home/app

# 1. Packages (cached until requirements.txt changes). CPU-only PyTorch.
COPY --chown=app requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --user torch torchvision --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir --user -r /tmp/requirements.txt

# 2. EasyOCR's English model, so the first scan isn't slow.
RUN python -c "import easyocr; easyocr.Reader(['en'], gpu=False)"

# 3. The app and only the data it loads (no .env: secrets come from the
#    server's backend/.env at run time, see docker-compose.yml).
COPY --chown=app backend /home/app/khurakh/backend
COPY --chown=app frontend /home/app/khurakh/frontend
COPY --chown=app datasets/medicines.csv.gz datasets/places.csv datasets/pharmacies.csv /home/app/khurakh/datasets/

WORKDIR /home/app/khurakh/backend
EXPOSE 8000
# Only Caddy can reach this port (it isn't published), so trusting the
# proxy headers is safe: Caddy sets X-Forwarded-For to the real visitor.
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
