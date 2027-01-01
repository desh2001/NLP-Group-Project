# Storage
```mermaid
erDiagram
 users ||--o{ projects : owns
 users ||--o{ datasets : imports
 projects ||--o{ jobs : schedules
 projects ||--o{ subtitle_revisions : retains
```
These are logical relations. Users have UUID keys, unique lowercased email, Argon2id hashes and a rotating session ID. Projects store upload references, size, metadata, latest job and version. Jobs keep stage, time, progress and errors. A unique project/version pair protects revision order. Each revision snapshots cue JSON with source IDs, timings, original text and available inference metadata. Dataset records and split statistics live in JSON. SQLAlchemy Core implements the schema. It is more compact than the proposed normalized research schema. Large projects incur a full snapshot per save. Deleting a project removes associated jobs, revisions and upload. Back up media and DB together.
