# SubLanka AI
Read PROJECT_STATUS.md and README.md and inspect git status before changes. Preserve unrelated work. Run commands from backend or frontend as indicated in README.

The goal is private, locally executable English-to-Sinhala subtitle research. Use Python 3.11, uv sync --frozen --extra ai and npm ci. Keep API authorization in app/main.py, SQLAlchemy metadata in db.py, processing transitions in tasks.py and reusable CLI logic in pipeline.py and subtitles.py. Run a single inference worker. New schema changes need explicit Alembic revisions. React uses a same-origin /api proxy, typed fetch and Query. Keep time values as integer milliseconds, normalize Unicode without stripping joiners, and run Ruff, Pytest, Prettier, the TypeScript build and Playwright after changes.

Use HF_HOME consistently across install, CLI and server. Keep weights, uploads, generated files and secrets out of Git. Never substitute a test fixture when AI fails. Do not enable B/C without a real trained adapter. Record exact model, data split and verification scope. Test only authorized media. Do not publish user files or datasets.
