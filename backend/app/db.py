import os
import time
import uuid

import sqlalchemy as sa

from .pipeline import ROOT

ROOT.mkdir(exist_ok=True, parents=True)
engine = sa.create_engine(
    os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'local.db'}"), pool_pre_ping=True
)
schema = sa.MetaData()


def uid():
    return uuid.uuid4().hex


def key():
    return sa.Column("id", sa.String(32), primary_key=True, default=uid)


def col(name, kind=sa.String, **kw):
    return sa.Column(name, kind, **kw)


def owner():
    return col("owner", sa.ForeignKey("users.id"), nullable=False)


users = sa.Table(
    "users", schema, key(), col("email", unique=True), col("password"), col("session")
)
projects = sa.Table(
    "projects",
    schema,
    key(),
    owner(),
    col("name"),
    col("created", sa.Float, default=time.time),
    col("filename"),
    col("file"),
    col("size", sa.BigInteger),
    col("media", sa.JSON),
    col("options", sa.JSON, default=dict),
    col("job"),
    col("count", sa.Integer, default=0),
    col("version", sa.Integer, default=0),
)
jobs = sa.Table(
    "jobs",
    schema,
    key(),
    owner(),
    col("project"),
    col("stage"),
    col("state"),
    col("progress", sa.Integer, default=0),
    col("error"),
    col("started", sa.Float, default=time.time),
    col("finished", sa.Float),
)
revisions = sa.Table(
    "subtitle_revisions",
    schema,
    key(),
    col("project"),
    col("version", sa.Integer),
    col("rows", sa.JSON),
    sa.UniqueConstraint("project", "version"),
)
datasets = sa.Table(
    "datasets",
    schema,
    key(),
    owner(),
    col("name"),
    col("data", sa.JSON),
    col("stats", sa.JSON),
)


def one(c, t, id, owner=None, lock=False):
    q = t.select().where(t.c.id == id)
    if owner:
        q = q.where(t.c.owner == owner)
    if lock:
        q = q.with_for_update()
    return c.execute(q).mappings().first()
