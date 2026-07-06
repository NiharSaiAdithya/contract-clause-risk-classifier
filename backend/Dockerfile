# Build context is the repo root (see docker-compose.yml) so this can copy ml/scripts/ alongside
# backend/ -- app/services/explain.py resolves ML_SCRIPTS_DIR relative to that sibling layout,
# same as it does in the native (non-Docker) local dev setup.
FROM python:3.14-slim

# tesseract-ocr is a system binary, not a pip package -- needed for parsing.py's scanned-PDF OCR
# fallback. pytesseract falls back to looking it up on PATH when the Windows-specific hardcoded
# path in parsing.py doesn't exist, which is exactly the case here.
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements-docker.txt backend/requirements-docker.txt
# requirements-docker.txt is a trimmed version of requirements.txt -- excludes jupyter/nbconvert/
# ipykernel (notebook execution), datasets/accelerate (training-time only), pytest/httpx (test
# suite only) -- none of which the running API server ever imports. See that file's own comment.
#
# The plain PyPI "torch" wheel for Linux pulls in the CUDA build (nvidia_cudnn/cublas/etc --
# several GB combined), even though this project only ever does CPU inference (confirmed: the
# local Windows venv has "torch 2.12.1+cpu", not the CUDA build -- Windows' default wheel doesn't
# bundle CUDA as separate pip deps the way Linux's does). Install the CPU-only build explicitly
# from PyTorch's own CPU wheel index first, so the later `-r requirements-docker.txt` install sees
# torch already satisfied and skips re-downloading/replacing it with the CUDA variant.
# --retries/--timeout: even the CPU wheel is ~200MB -- on a slow/flaky connection a single dropped
# connection mid-download otherwise fails the whole build with no retry.
RUN pip install --no-cache-dir --retries 10 --timeout 120 \
    torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir --retries 10 --timeout 120 -r backend/requirements-docker.txt

COPY backend backend
COPY ml/scripts ml/scripts

WORKDIR /app/backend
EXPOSE 8000

COPY backend/docker-entrypoint.sh /app/backend/docker-entrypoint.sh
RUN chmod +x /app/backend/docker-entrypoint.sh

ENTRYPOINT ["/app/backend/docker-entrypoint.sh"]
