# HTTP API
Use [Swagger](http://localhost:8000/docs) for schemas and a live client. Routes begin with /api/v1. Cookies are HttpOnly, same-site strict. One active session per account. Register and login accept email and password (10–128 characters). POST /auth/refresh rotates the session, POST /auth/logout invalidates it. GET /auth/me returns the email.

1. POST /projects or /uploads using multipart name and file. GET /projects and GET /projects/{id} include the current task. GET /projects/{id}/media supports browser playback.
2. POST /projects/{id}/process with JSON such as {"whisper":"small","device":"cpu","track":0,"model":"A","transcript_only":true}. Tracks are zero-based. GET /jobs/{id} reports stage. POST /jobs/{id}/cancel or /retry.
3. GET /projects/{id}/subtitles and PUT the returned version plus the edited rows array. Each cue includes start, end, en, si and optional source. Resolve 409 conflicts by retrieving the newest revision.
4. GET /projects/{id}/export?fmt=srt&lang=si downloads UTF-8. Formats include vtt, csv, txt and json. English and bilingual text use en and both. CSV and JSON include both languages. DELETE /projects/{id} removes a project.
5. GET /models reports weight sizes. POST /datasets/import takes multipart CSV. GET /datasets lists imports and GET /datasets/{id} returns grouped JSON. GET /health checks the API process. GET /ready checks DB access.

Ownership failures return 404. Invalid input usually returns 422. No public training or arbitrary model download endpoint is exposed.
