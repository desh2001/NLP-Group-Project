# Local setup
Install Git, uv, Python 3.11, FFmpeg with ffprobe and libass, Node 20.19+ and a Sinhala font. Use two terminals. Start in the repository root.

```powershell
cd backend
$env:HF_HOME="$PWD\storage\hf"
$env:UV_CACHE_DIR="$PWD\storage\uv-cache"
uv sync --frozen --extra ai
.\.venv\Scripts\python.exe -m app.cli install --whisper small.en
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

```powershell
cd frontend
npm ci
npm run dev
```

On Linux set export HF_HOME="$PWD/storage/hf" in backend, use .venv/bin/python and run the same module commands. SQLite initializes automatically. For manual-only operation omit --extra ai and the model install. For ASR without PyTorch, sync with --extra ai --no-install-package torch and provide cached Whisper weights. Enable HF_HUB_OFFLINE=1 only after installation. The default cache is the Hugging Face user cache unless HF_HOME is set. Set it again in each terminal.

The upload limit MAX_MB defaults to 2048. STORAGE defaults to storage under the working directory. Set JWT_SECRET to a persistent random value for sessions across restarts. These variables must be set in the local process environment. Compose reads .env at the repository root.
