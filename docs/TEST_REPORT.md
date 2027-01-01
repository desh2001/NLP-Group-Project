# Verification report
Windows, Python 3.11.9, Node 20.19.4, FFmpeg 9.1, Chrome. Tests used an isolated SQLite database and local executor.

| Check | Observation |
|---|---|
| Backend pytest | 7 passed, 1 skipped (real NLLB), Starlette/AnyIO deprecation warning |
| Frontend | TypeScript and Vite production build passed. Prettier applied. |
| Browser | 7 passed including an authorized synthetic video and manual Sinhala correction |
| Desktop/mobile | Landing demo interaction and horizontal overflow checked at 1920×1080, 1366×768, 1024×768, 768×1024 and 390×844. Inspected desktop and phone screenshots. |
| FFmpeg | Extracted PCM, verified mov_text stream and inspected a burned-in Sinhala sample frame |
| Speech | Real offline CPU Faster-Whisper small returned the synthetic speech with ten word timestamps. Validated SRT and VTT. |
| Data | 13 synthetic pairs across 10 movies yielded 11 train, 1 validation and 1 test |
| Infrastructure | Ruff, lock check, both Compose configurations and SQLite Alembic upgrade to 0001 passed |

The API recovery test deliberately injects a failure and uses a test-only translation fixture. Browser video test used REAL_TRANSLATION unset. The Sinhala line was entered manually. No model accuracy or training claim follows. See README for reproduction commands.

## Remaining risk
* Critical for the research objective — NLLB and trained adapters have not been verified with real weights. Do not report translation results.
* High — Docker engine unavailable, PostgreSQL/Redis/Celery runtime and GPU not exercised. Test on a configured machine. Do not expose local development deployment publicly.
* Medium — No long-film benchmark, semantic split alignment or recovery from partially processed stages. Check editor memory and revision growth.
* Low — Starlette test client deprecation and Vite dependency directive warnings. ESLint and full accessibility review are pending.
