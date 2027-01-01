# NLP-Group-Project
## SubLanka AI

Every dialogue. Naturally Sinhala.

This repository contains a local research studio for English movies and timed text. Read [project status](PROJECT_STATUS.md), [test evidence](docs/TEST_REPORT.md) and the [Sinhala guide](docs/SINHALA_GUIDE.md) before use. Real English transcription and manual Sinhala editing have been exercised. Neural translation and training require separate weights and validation.

### Start on this Windows workspace

The prepared .venv-lite includes the API and Faster-Whisper. It omits torch. Start in the repository root in two terminals.

```powershell
cd backend
$env:HF_HOME="$PWD\storage\hf"
.\.venv-lite\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

```powershell
cd frontend
npm run dev
```

Open [the studio](http://localhost:5173), register and create a project. Choose **small** and **Transcribe English only** for the cached speech model or **Edit manually** for English SRT/VTT. Enter Sinhala, save and export. See [Swagger](http://localhost:8000/docs) and the [manual](docs/USER_MANUAL.md).

### Fresh installation and real translation

Install uv, Python 3.11, FFmpeg/FFprobe, Node 20.19+ and Git. Use these commands from the root. Set HF_HOME in every session. Do not start competing model downloads against a cache that is already updating.

```powershell
cd backend
$env:HF_HOME="$PWD\storage\hf"
$env:HF_HUB_DISABLE_XET="1"
uv sync --frozen --extra ai
.\.venv\Scripts\Activate.ps1
python -m app.cli install --whisper small
python -m uvicorn app.main:app
```

From a second terminal run **cd frontend**, **npm ci**, then **npm run dev**. The default CLI speech model is small.en. To install it, replace small with small.en above. For Docker run **docker compose up --build** from the root and **docker compose exec worker python -m app.cli install --whisper small.en** in another terminal. Docker volumes are separate from the Windows cache. See [installation](docs/INSTALLATION.md) and [deployment](docs/DEPLOYMENT.md).

### CLI

Run from backend with the environment activated. Supply authorized files. Add --transcript_only for English output without translation. For long media allow roughly 115 MB of temporary WAV space per hour. Movie embedding expects MP4-compatible input streams.

```sh
python -m app.cli generate --input sample.mp4 --output sample.si.srt --device cpu --whisper small
python -m app.cli generate --input sample.en.srt --output sample.si.vtt
python -m app.video preview sample.mkv preview.mp4
python -m app.video embed sample.mp4 embedded.mp4 --subs sample.si.srt
python -m app.video burn sample.mp4 burned.mp4 --subs sample.si.srt
```

### Research and tests

From backend run **uv sync --frozen --extra ai --extra research** and activate the environment. The default data is synthetic. Keep real experiments under a separate STORAGE root. Follow [data preparation](docs/DATASET_PREPARATION.md), [training](docs/MODEL_TRAINING.md) and [evaluation](docs/MODEL_EVALUATION.md).

```powershell
python -m app.research prepare
python -m app.research train --model B
python -m app.research train --model C
python -m app.research evaluate --model A
python -m app.research evaluate --model B
python -m app.research evaluate --model C
python -m app.research plot
ruff check app migrations tests
python -m pytest -q
```

For real inference use a short English clip with speech. The path below refers to the locally generated sample, excluded from Git. For a fresh clone replace it with your own absolute path. Use the same activated backend environment for the browser server. Leave REAL_TRANSLATION unset for transcript-only browser testing. Leave REAL_VIDEO unset to skip both real-media tests.

```powershell
$env:REAL_VIDEO="$PWD\storage\train.mp4"
$env:WHISPER="small"
python -m pytest -q -k real_video
cd ../frontend
npm run build
npx playwright install chromium
$env:REAL_TRANSLATION="1"
npm test
```

### Repository map

- backend/app contains FastAPI routes, SQLAlchemy storage, Celery tasks, CLI, video processing, inference, subtitle layout and experiments.
- backend/migrations and backend/tests hold Alembic and Pytest.
- frontend/src and frontend/tests hold the React studio and Playwright.
- machine-learning contains configurations, synthetic data and seven notebooks.
- docs contains the [architecture](docs/ARCHITECTURE.md), [API](docs/API_DOCUMENTATION.md), [pipeline](docs/NLP_PIPELINE.md), [troubleshooting](docs/TROUBLESHOOTING.md) and other guides.
- scripts contains Compose launchers. Runtime storage, secrets, datasets and model weights are ignored.

Use only authorized content. NLLB is for non-commercial research. Review [license notes](docs/MODEL_LICENSES.md). No paid AI service or external inference key is used.

On this Windows workspace, after the full environment and local model files are present, run **.\scripts\verify-ai.ps1** from the repository root for a CPU smoke test on the generated clip. To supply another file, use **-Video** with an absolute path. Output is under backend/storage/verification-*.log and the corresponding .si.srt. This check does not train any model.
