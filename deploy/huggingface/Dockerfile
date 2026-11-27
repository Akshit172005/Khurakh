# Khurakh on Hugging Face Spaces (Docker, CPU basic).
#
# This file lives in the GitHub repo (deploy/huggingface) and is uploaded to
# the Space by .github/workflows/deploy-huggingface.yml on every push to main,
# together with requirements.txt and COMMIT (the GitHub commit to deploy).
# The app code is fetched from GitHub at that exact commit.

FROM python:3.12-slim

# OpenCV (used by EasyOCR) needs these system libraries; git fetches the code.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git libgl1 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/*

# Hugging Face runs Spaces as user 1000.
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    ENABLE_DOCS=0 \
    ALLOW_FRAMING_FROM=https://huggingface.co \
    FORWARDED_ALLOW_IPS=*
WORKDIR /home/user

# 1. Packages (cached until requirements.txt changes). CPU-only PyTorch is
#    far smaller than the default build.
COPY --chown=user requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --user torch torchvision --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir --user -r /tmp/requirements.txt

# 2. EasyOCR's English model, so the first scan isn't slow.
RUN python -c "import easyocr; easyocr.Reader(['en'], gpu=False)"

# 3. The app at the commit that was pushed (COMMIT changes on every deploy,
#    so this step always runs again). The GitHub repo is private: the build
#    reads a read-only token from the Space secret GITHUB_TOKEN. It is used
#    only for this download and is not stored in the image or in git config.
ARG REPO=github.com/Akshit172005/Khurakh.git
COPY --chown=user COMMIT /tmp/COMMIT
RUN --mount=type=secret,id=GITHUB_TOKEN,mode=0444,required=true \
    git init -q app \
 && cd app \
 && git fetch -q --depth 1 "https://x-access-token:$(cat /run/secrets/GITHUB_TOKEN)@$REPO" "$(cat /tmp/COMMIT)" \
 && git checkout -q FETCH_HEAD \
 && rm -rf .git datasets/clean_dataset1.csv datasets/pharmacies_export.csv

WORKDIR /home/user/app/backend
EXPOSE 7860
# --proxy-headers (+ FORWARDED_ALLOW_IPS above): Hugging Face sits in front of
# the app; this gives the rate limits each visitor's own address.
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers"]
