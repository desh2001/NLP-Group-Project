import os
import secrets
import time
from pathlib import Path
from typing import Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError

from .db import datasets, engine, jobs, one, projects, revisions, schema, uid, users
from .pipeline import BASE, FORMATS, ROOT, probe
from .subtitles import Options, issues, render
from .tasks import dispatch, update

app = FastAPI(title="SubLanka AI")
api = APIRouter(prefix="/api/v1")
if engine.dialect.name == "sqlite":
    schema.create_all(engine)
secret = os.getenv("JWT_SECRET") or secrets.token_hex(32)
hasher = PasswordHasher()


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


def require(ok, msg="Not found", code=404):
    if not ok:
        raise HTTPException(code, msg)


def identity(request, kind="access"):
    try:
        claims = jwt.decode(request.cookies.get(kind, ""), secret, algorithms=["HS256"])
        with engine.connect() as c:
            u = one(c, users, claims["sub"])
        require(
            u and u.session == claims["sid"] and claims["kind"] == kind,
            "Sign in again",
            401,
        )
        return u
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in required") from None


def user(request: Request):
    return identity(request).id


def tokens(response, id, sid):
    for name, ttl in [("access", 1800), ("refresh", 604800)]:
        value = jwt.encode(
            {"sub": id, "kind": name, "sid": sid, "exp": int(time.time()) + ttl},
            secret,
            algorithm="HS256",
        )
        response.set_cookie(
            name,
            value,
            max_age=ttl,
            httponly=True,
            samesite="strict",
            secure=os.getenv("HTTPS") == "1",
        )
    return {"id": id}


@api.post("/auth/register")
def register(data: Credentials, response: Response):
    id, sid = uid(), uid()
    try:
        with engine.begin() as c:
            c.execute(
                users.insert().values(
                    id=id,
                    email=data.email.lower(),
                    password=hasher.hash(data.password),
                    session=sid,
                )
            )
    except IntegrityError:
        raise HTTPException(409, "Email already registered") from None
    return tokens(response, id, sid)


@api.post("/auth/login")
def login(data: Credentials, response: Response):
    with engine.connect() as c:
        u = (
            c.execute(users.select().where(users.c.email == data.email.lower()))
            .mappings()
            .first()
        )
    require(u, "Invalid credentials", 401)
    try:
        hasher.verify(u.password, data.password)
    except VerifyMismatchError:
        raise HTTPException(401, "Invalid credentials") from None
    sid = uid()
    with engine.begin() as c:
        c.execute(users.update().where(users.c.id == u.id).values(session=sid))
    return tokens(response, u.id, sid)


@api.post("/auth/refresh")
def refresh(request: Request, response: Response):
    u = identity(request, "refresh")
    sid = uid()
    with engine.begin() as c:
        require(
            c.execute(
                users.update()
                .where(users.c.id == u.id, users.c.session == u.session)
                .values(session=sid)
            ).rowcount,
            "Expired",
            401,
        )
    return tokens(response, u.id, sid)


@api.post("/auth/logout")
def logout(response: Response, u=Depends(user)):
    with engine.begin() as c:
        c.execute(users.update().where(users.c.id == u).values(session=None))
    for name in ["access", "refresh"]:
        response.delete_cookie(name)


@api.get("/auth/me")
def me(request: Request):
    return {"email": identity(request).email}


@api.get("/health")
def health():
    return {"status": "ok"}


@api.get("/ready")
def ready():
    with engine.connect() as c:
        c.execute(users.select().limit(0))
    return health()


def owned(c, t, id, u, lock=False):
    p = one(c, t, id, u, lock)
    require(p)
    return p


def detail(c, p):
    return {
        **{k: v for k, v in p.items() if k not in ("owner", "file")},
        "task": one(c, jobs, p.job) if p.job else None,
    }


@api.get("/projects")
def index(u=Depends(user)):
    with engine.connect() as c:
        return [
            detail(c, p)
            for p in c.execute(
                projects.select()
                .where(projects.c.owner == u)
                .order_by(projects.c.created.desc())
            ).mappings()
        ]


@api.get("/projects/{id}")
def project(id: str, u=Depends(user)):
    with engine.connect() as c:
        return detail(c, owned(c, projects, id, u))


@api.post("/projects")
@api.post("/uploads")
def upload(
    file: UploadFile, name: str = Form(min_length=1, max_length=120), u=Depends(user)
):
    suffix = Path(file.filename or "").suffix.lower()
    require(suffix in FORMATS, "Unsupported extension", 415)
    id = uid()
    path = ROOT / (id + suffix)
    size = 0
    try:
        with path.open("xb") as out:
            while chunk := file.file.read(1024**2):
                size += len(chunk)
                require(
                    size <= int(os.getenv("MAX_MB", "2048")) * 1024**2,
                    "Upload too large",
                    413,
                )
                out.write(chunk)
        media = probe(path)
        with engine.begin() as c:
            c.execute(
                projects.insert().values(
                    id=id,
                    name=name,
                    owner=u,
                    file=path.name,
                    filename=file.filename,
                    size=size,
                    media=media,
                )
            )
    except Exception as e:
        path.unlink(missing_ok=True)
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(
            422,
            "Cannot read file. Check media format, audio track and FFprobe installation.",
        ) from e
    return project(id, u)


@api.get("/projects/{id}/media")
def media(id: str, u=Depends(user)):
    with engine.connect() as c:
        p = owned(c, projects, id, u)
    return FileResponse(
        ROOT / p.file,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )


def idle(c, p):
    if p.job:
        require(
            one(c, jobs, p.job).state not in ("QUEUED", "RUNNING"),
            "Processing in progress",
            409,
        )


@api.delete("/projects/{id}")
def remove(id: str, u=Depends(user)):
    with engine.begin() as c:
        p = owned(c, projects, id, u, True)
        idle(c, p)
        for table in [jobs, revisions]:
            c.execute(table.delete().where(table.c.project == id))
        c.execute(projects.delete().where(projects.c.id == id))
    (ROOT / p.file).unlink(missing_ok=True)


@api.post("/projects/{id}/process")
def start(id: str, opt: Options, u=Depends(user)):
    j = uid()
    with engine.begin() as c:
        p = owned(c, projects, id, u, True)
        idle(c, p)
        require(
            opt.track < max(1, len(p.media["tracks"])) and opt.minimum <= opt.maximum,
            "Invalid track or duration",
            422,
        )
        c.execute(
            jobs.insert().values(
                id=j, project=id, owner=u, state="QUEUED", stage="Waiting"
            )
        )
        c.execute(
            projects.update()
            .where(projects.c.id == id)
            .values(job=j, options=opt.model_dump())
        )
    try:
        dispatch(j)
    except Exception:
        with engine.begin() as c:
            update(
                c, j, state="FAILED", error="Queue unavailable", finished=time.time()
            )
    return job(j, u)


@api.get("/jobs/{id}")
def job(id: str, u=Depends(user)):
    with engine.connect() as c:
        return owned(c, jobs, id, u)


@api.post("/jobs/{id}/cancel")
def cancel(id: str, u=Depends(user)):
    with engine.begin() as c:
        t = owned(c, jobs, id, u, True)
        require(t.state in ("QUEUED", "RUNNING"), "Job already finished", 409)
        update(c, id, state="CANCELLED", finished=time.time())


@api.post("/jobs/{id}/retry")
def retry(id: str, u=Depends(user)):
    t = job(id, u)
    require(t.state in ("FAILED", "CANCELLED"), "Cannot retry", 409)
    return start(t.project, Options(**project(t.project, u)["options"]), u)


class Cue(BaseModel):
    start: int = Field(ge=0)
    end: int = Field(gt=0, le=359999999)
    si: str = Field(max_length=8000)
    en: str = Field(max_length=8000)
    source: int | None = None


class Edit(BaseModel):
    version: int
    rows: list[Cue] = Field(min_length=1, max_length=50000)


def current(c, p):
    if not p.version:
        return []
    return (
        c.execute(
            revisions.select().where(
                revisions.c.project == p.id, revisions.c.version == p.version
            )
        )
        .mappings()
        .one()["rows"]
    )


@api.get("/projects/{id}/subtitles")
def subtitles(id: str, u=Depends(user)):
    with engine.connect() as c:
        p = owned(c, projects, id, u)
        return {"version": p.version, "rows": current(c, p)}


@api.put("/projects/{id}/subtitles")
def save(id: str, data: Edit, u=Depends(user)):
    with engine.begin() as c:
        p = owned(c, projects, id, u, True)
        idle(c, p)
        require(
            p.version == data.version,
            "Newer revision exists. Reload before editing.",
            409,
        )
        original = {
            r["source"]: r for r in current(c, p) if r.get("source") is not None
        }
        rows = [{**original.get(r.source, {}), **r.model_dump()} for r in data.rows]
        try:
            issues(rows, Options(**p.options))
        except ValueError as e:
            raise HTTPException(422, str(e)) from None
        if p.media["tracks"]:
            require(
                rows[-1]["end"] <= round(p.media["duration"] * 1000),
                "Cue exceeds media duration",
                422,
            )
        c.execute(
            revisions.insert().values(project=id, version=p.version + 1, rows=rows)
        )
        c.execute(
            projects.update()
            .where(projects.c.id == id)
            .values(version=p.version + 1, count=len(rows))
        )
    return {"version": p.version + 1, "rows": rows}


@api.get("/projects/{id}/export")
def export(
    id: str,
    fmt: Literal["srt", "vtt", "txt", "json", "csv"] = "srt",
    lang: Literal["si", "en", "both"] = "si",
    u=Depends(user),
):
    rows = subtitles(id, u)["rows"]
    require(rows, "No subtitles yet", 409)
    if fmt in ("srt", "vtt", "txt") and lang != "en":
        require(
            all(r["si"].strip() for r in rows),
            "Translate all cues before exporting Sinhala",
            422,
        )
    return Response(
        render(rows, fmt, lang),
        media_type="text/plain",
        headers={
            "Content-Disposition": f'attachment; filename="subtitles.{lang}.{fmt}"'
        },
    )


@api.get("/models")
def models(u=Depends(user)):
    try:
        from huggingface_hub import try_to_load_from_cache
    except ImportError:

        def try_to_load_from_cache(*args):
            return None

    result = []
    for name in [
        "tiny.en",
        "base.en",
        "small.en",
        "small",
        "medium.en",
        "large-v3",
        "A",
        "B",
        "C",
    ]:
        if name in ["B", "C"]:
            folder = ROOT / "models" / name
            path = (
                folder / "adapter_model.safetensors"
                if (folder / "trained.json").exists()
                else None
            )
        else:
            path = try_to_load_from_cache(
                BASE if name == "A" else "Systran/faster-whisper-" + name,
                "pytorch_model.bin" if name == "A" else "model.bin",
            )
        result.append(
            {
                "name": name,
                "size": Path(path).stat().st_size
                if isinstance(path, (str, Path)) and Path(path).is_file()
                else 0,
            }
        )
    return result


@api.post("/datasets/import")
def dataset(file: UploadFile, u=Depends(user)):
    from .research import prepare

    raw = file.file.read(10000001)
    require(len(raw) <= 10000000, "Dataset exceeds 10 MB", 413)
    try:
        data, stats = prepare(raw.decode("utf-8-sig"))
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(422, str(e)) from None
    with engine.begin() as c:
        c.execute(
            datasets.insert().values(
                owner=u, name=file.filename, data=data, stats=stats
            )
        )
    return stats


@api.get("/datasets")
def catalog(u=Depends(user)):
    with engine.connect() as c:
        return (
            c.execute(
                datasets.select()
                .with_only_columns(datasets.c.id, datasets.c.name, datasets.c.stats)
                .where(datasets.c.owner == u)
            )
            .mappings()
            .all()
        )


@api.get("/datasets/{id}")
def records(id: str, u=Depends(user)):
    with engine.connect() as c:
        return owned(c, datasets, id, u)["data"]


app.include_router(api)
