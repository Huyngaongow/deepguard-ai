FROM python:3.12-slim-bookworm AS build
WORKDIR /app
RUN pip install --no-cache-dir uv==0.14.0
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-vie tesseract-ocr-eng && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=build /app/.venv ./.venv
COPY deepguard ./deepguard
COPY migrations ./migrations
COPY alembic.ini ./
RUN chmod -R a+rX deepguard migrations && chmod a+r alembic.ini
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "deepguard.main:app", "--host", "0.0.0.0", "--no-access-log"]
