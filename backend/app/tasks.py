import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor

from celery import Celery

from .db import engine, jobs, one, projects, revisions
from .pipeline import ROOT, generate
from .subtitles import Options

broker = os.getenv("REDIS_URL")
queue = Celery("sublanka", broker=broker)
pool = ThreadPoolExecutor(1)


class Cancelled(Exception):
    pass


def update(c, j, **changes):
    if not c.execute(
        jobs.update()
        .where(jobs.c.id == j, jobs.c.state.in_(["QUEUED", "RUNNING"]))
        .values(**changes)
    ).rowcount:
        raise Cancelled()


@queue.task
def process(j):
    def tick(stage, progress):
        with engine.begin() as c:
            update(c, j, stage=stage, progress=progress)

    try:
        with engine.begin() as c:
            task = one(c, jobs, j, lock=True)
            if not task or task.state != "QUEUED":
                return
            update(c, j, state="RUNNING", stage="Validating")
            p = one(c, projects, task.project)
        rows = generate(ROOT / p.file, Options(**p.options), tick)
        with engine.begin() as c:
            update(
                c,
                j,
                state="COMPLETED",
                stage="Ready",
                progress=100,
                finished=time.time(),
            )
            if not c.execute(
                projects.update()
                .where(projects.c.id == p.id, projects.c.job == j)
                .values(version=p.version + 1, count=len(rows))
            ).rowcount:
                raise Cancelled()
            c.execute(
                revisions.insert().values(
                    project=p.id, version=p.version + 1, rows=rows
                )
            )
    except Cancelled:
        return
    except Exception as exc:
        logging.exception("Job failed %s", j)
        with engine.begin() as c:
            try:
                update(
                    c,
                    j,
                    state="FAILED",
                    error=str(exc).replace(str(ROOT), "storage")[:600],
                    finished=time.time(),
                )
            except Cancelled:
                return


def dispatch(j):
    if broker:
        process.apply_async(args=[j], retry=False)
    else:
        pool.submit(process, j)
