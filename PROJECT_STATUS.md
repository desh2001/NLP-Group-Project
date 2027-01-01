# SubLanka AI status

Phase 8, partial verification. The local application is usable for English transcription and manual Sinhala subtitle editing. End-to-end machine translation and research training remain unverified. Do not describe the research as complete.

## Implemented and exercised

1. Python 3.11 and Node 20, dependency locks, local SQLite, CLI and web startup. Compose CPU and GPU configuration parsed. Alembic revision 0001 applied on SQLite.
2. FFprobe metadata, selected-track extraction, chunked PCM, offline Faster-Whisper small on CPU, VAD, timed words, English SRT and VTT round trip. Real NLLB tokenizer mapped sin_Sinh to 256153. NLLB generation code exists but weights are incomplete.
3. Private registration/login, refresh/logout, upload, queued jobs, progress, failure handling and retry, revisions, exports and ownership checks. SQLite/local executor exercised. See docs/API_DOCUMENTATION.md for the implemented subset.
4. React landing demo, registration, dashboard, project history, model inventory, datasets, report comparison, settings and help.
5. Browser playback, audio peaks, timeline, editing, seeking, save and SRT download. Video preview conversion, embedding and burn-in are CLI tools. Inspected a frame with a manually written Sinhala subtitle.
6. NFC normalization, rule-based hints for names and numbers, 50 unreviewed phrase drafts, grapheme wrapping and quality checks. Context input is gated by adapter choice.
7. Synthetic CSV preparation, group isolation and metric functions tested. LoRA training, evaluation, graphs, notebook execution, adapter reload and CUDA are unverified. No trained checkpoint, human study or research scores exist.
8. Seven Pytest tests passed, real translation skipped. Seven Playwright tests passed including real Whisper and manually edited Sinhala. Ruff, type check and Vite build passed. See docs/TEST_REPORT.md.

## Local handoff

Docker Desktop's Linux engine was stopped. Use README's .venv-lite instructions for the working CPU setup. The real small model is in the ignored backend/storage/hf cache. small.en is a different download. The running lightweight API has no torch. Restart using .venv for neural translation once installation finishes. A previous partial Hugging Face cache remains in the user profile. Runtime media, caches and logs are excluded from Git.

The last observed full uv sync was downloading PyTorch. The NLLB pytorch_model.bin transfer to D: was incomplete. A local scripts/verify-ai.ps1 -WaitMinutes 240 process was launched to run the real test and generate an SRT once both files arrive. Check backend/storage/verification-*.log and the matching .si.srt. No log or a timeout is not a pass. If interrupted, follow README fresh installation using the same HF_HOME, then run scripts/verify-ai.ps1 from the repository root. Run the opt-in REAL_TRANSLATION browser test after that. Reopen the output in a player and obtain a native speaker review.

## Outstanding work

- Complete the real translation and Docker/GPU checks. Measure cold start, memory and multi-hour synchronization. Test failures between stages. Job retries currently restart processing.
- Expand the compact SQLAlchemy Core schema and batch revision API if normalized per-segment research records are needed. Missing features include per-cue retranslation, resumable inference, persistent translation cache, model management downloads in the UI, server training scheduling, pagination, resource quotas and per-user retention controls.
- Complete semantic NER, actual glossary preservation, reviewed idioms, style adaptation, context-window settings and word-aware segmentation. Current hints are heuristic and no conversational control is claimed.
- Add remaining UI controls such as timeline zoom, playback-specific full-screen captions, revision browsing, warning navigation and saved per-user settings. Current interface uses custom React controls, Tailwind and CSS without shadcn, RHF, Zod, Recharts or ESLint. Test all studio pages on mobile.
- Obtain authorized reviewed dialogue pairs and references. Validate notebooks, training and checkpoint loading before producing comparisons. Exact English deduplication can drop valid alternate translations. Check scene order and film identity manually. Do not train on held-out material.
