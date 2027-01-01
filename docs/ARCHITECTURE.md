# Architecture
```mermaid
flowchart LR
 Browser --> Vite --> FastAPI
 FastAPI --> PostgreSQL
 FastAPI --> Redis --> Celery
 Celery --> PostgreSQL
 Celery --> FFmpeg --> Whisper --> NLLB
 FastAPI --> Media
 Celery --> Media
```
A single local process can use SQLite with an in-process one-thread executor. Compose isolates inference in a solo worker. Pass only job IDs to the broker.

```mermaid
sequenceDiagram
 participant UI
 participant API
 participant Worker
 UI->>API: Upload media and inspect
 API-->>UI: Project and tracks
 UI->>API: Start job
 API-->>UI: Job ID
 API->>Worker: Enqueue
 loop Until terminal
 UI->>API: Poll project
 Worker->>API: Persist progress through shared DB
 end
 UI->>API: Save versioned cues
```

```mermaid
stateDiagram-v2
 [*] --> QUEUED
 QUEUED --> RUNNING
 QUEUED --> CANCELLED
 QUEUED --> FAILED
 RUNNING --> FAILED
 RUNNING --> CANCELLED
 RUNNING --> COMPLETED
 FAILED --> QUEUED: New attempt
 CANCELLED --> QUEUED: New attempt
```
Cancellation is cooperative at FFmpeg waits, segment and batch boundaries. A single generation call may finish before cancellation takes effect. A failed run leaves the last saved revision intact.
