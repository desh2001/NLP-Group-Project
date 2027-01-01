FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.28 /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-noto-core libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY pyproject.toml uv.lock ./
ARG GPU=0
RUN uv sync --frozen --extra ai --no-dev && if [ "$GPU" = "1" ]; then uv pip install --reinstall-package torch torch==2.8.0 --index-url https://download.pytorch.org/whl/cu128; fi
ENV PATH="/srv/.venv/bin:$PATH" HF_HOME=/models STORAGE=/storage
COPY app app
COPY alembic.ini .
COPY migrations migrations
CMD ["uvicorn","app.main:app","--host","0.0.0.0"]
