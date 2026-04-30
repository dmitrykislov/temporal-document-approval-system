FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN pip install --no-cache-dir \
        "temporalio==1.7.0" \
        "fastapi==0.115.0" \
        "pydantic==2.7.0" \
        "httpx==0.27.0" \
        "uvicorn==0.30.0"

COPY src ./src

RUN mkdir -p /app/data

EXPOSE 8090

CMD ["python", "-m", "src.doc_approval.worker"]
