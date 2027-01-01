# Troubleshooting
* If Docker reports dockerDesktopLinuxEngine is missing, start Docker Desktop in Linux container mode and wait for docker info. Alternatively use the local instructions.
* For unavailable weights, compare HF_HOME between the installer and the API or worker. Use --whisper small for the cached multilingual small model. small.en is a different snapshot. Run the install command with network access. Never rename a partial file as weights.
* If PyTorch is absent, only transcript and manual modes are usable. Use uv sync --frozen --extra ai. If memory is limited choose CPU, batch 1 and beams 1. Avoid concurrent workers. Allow room for both cache and installation.
* For a low-space Windows system drive set HF_HOME and UV_CACHE_DIR on a larger volume before installation. Avoid moving a live cache during a download.
* A 409 save means another revision was saved or processing is active. Copy unsaved text before reloading. A stopped worker can leave a job running. Cancel and retry.
* If a font is missing install Noto Sans Sinhala for libass. The browser bundles its own copy. FFmpeg requires a build with subtitles, AAC and H.264 support.
* A timing conflict means there is no positive interval left. Reduce the minimum gap or delay and correct overlapping source cues.
