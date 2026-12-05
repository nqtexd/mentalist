import json
import os
import shutil
import tempfile
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from dotenv import load_dotenv
from .science import VERSION, scenario
from .render import render
from .validation import validate

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
HOSTED = bool(os.getenv("VERCEL"))
DATA = Path(
    os.getenv("DATA_DIR")
    or (Path(tempfile.gettempdir()) / "mentalist" if HOSTED else ROOT / "data")
).resolve()
url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or ""
POSTGRES = url.startswith(("postgres://", "postgresql://"))
if HOSTED and not POSTGRES:
    raise RuntimeError(
        "Connect a Postgres store to the Vercel project before deploying."
    )
if url and not POSTGRES and not url.startswith("sqlite:///"):
    raise ValueError("Use a sqlite:/// database URL")
DB = Path(url[10:]).resolve() if url and not POSTGRES else DATA / "rxguard.sqlite3"


def now():
    return datetime.now(timezone.utc).isoformat()


class PostgresConnection:
    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=()):
        if sql == "begin immediate":
            sql = "select pg_advisory_xact_lock(712493)"
        return self.conn.execute(sql.replace("?", "%s"), params)

    def executemany(self, sql, params):
        with self.conn.cursor() as cursor:
            cursor.executemany(sql.replace("?", "%s"), params)


@contextmanager
def db():
    if POSTGRES:
        import psycopg

        with psycopg.connect(url, connect_timeout=10) as conn:
            yield PostgresConnection(conn)
        return
    conn = sqlite3.connect(DB, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("pragma foreign_keys=on")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init():
    DATA.mkdir(parents=True, exist_ok=True)
    DB.parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        schema = """
        pragma journal_mode=wal;
        create table if not exists datasets(id text primary key, meta text not null);
        create table if not exists cases(id text primary key, dataset text references datasets on delete cascade, meta text not null, flagged integer default 0);
        create index if not exists dataset_cases on cases(dataset,id);
        create table if not exists runs(id text primary key, dataset text references datasets, status text, meta text, finished text);
        create table if not exists results(run text references runs, item text references cases, meta text, primary key(run,item));
        """
        if POSTGRES:
            conn.execute("begin immediate")
            for statement in schema.split(";"):
                if statement.strip() and "pragma" not in statement:
                    conn.execute(
                        statement.strip()
                        .replace(
                            "(id text primary",
                            "(rowid bigserial unique, id text primary",
                        )
                        .replace(
                            "results(run text",
                            "results(rowid bigserial unique, run text",
                        )
                    )
            conn.execute(
                "create table if not exists images(item text primary key references cases on delete cascade, png bytea not null)"
            )
            conn.execute(
                "update runs set status='interrupted', finished=? where status in ('running','cancelling') and (meta::json->>'created')::timestamptz < now() - interval '6 minutes'",
                (now(),),
            )
            return
        conn.executescript(schema)
        conn.execute(
            "update runs set status='interrupted', finished=? where status in ('running','cancelling')",
            (now(),),
        )


def generate(config):
    ident = uuid4().hex
    folder = DATA / "datasets" / ident
    folder.mkdir(parents=True)
    try:
        cases = []
        for index in range(config.count):
            for c in scenario(config, index):
                c["id"] = ident + "-" + c["local_id"]
                c["dataset"] = ident
                im, c["boxes"] = render(c)
                im.save(folder / (c["local_id"] + ".png"))
                cases.append(c)
        validate(cases, folder)
        meta = dict(
            id=ident,
            created=now(),
            version=VERSION,
            validated=True,
            questions=len(cases),
            **config.model_dump(),
        )
        with db() as conn:
            conn.execute(
                "insert into datasets(id,meta) values(?,?)", (ident, json.dumps(meta))
            )
            conn.executemany(
                "insert into cases(id,dataset,meta) values(?,?,?)",
                [(c["id"], ident, json.dumps(c)) for c in cases],
            )
            if POSTGRES:
                conn.executemany(
                    "insert into images(item,png) values(?,?)",
                    ((c["id"], image_path(c).read_bytes()) for c in cases),
                )
        if POSTGRES:
            shutil.rmtree(folder)
        return meta
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def rows(sql, params=()):
    with db() as conn:
        return list(conn.execute(sql, params))


def datasets():
    return [
        json.loads(r[0]) for r in rows("select meta from datasets order by rowid desc")
    ]


def cases(ident):
    return [
        dict(json.loads(r[0]), flagged=bool(r[1]))
        for r in rows(
            "select meta, flagged from cases where dataset=? order by id", (ident,)
        )
    ]


def image_path(c):
    return DATA / "datasets" / c["dataset"] / (c["local_id"] + ".png")


def results(ident=None):
    sql = "select meta from results"
    return [
        json.loads(r[0])
        for r in rows(
            sql + (" where run=?" if ident else "") + " order by rowid",
            (ident,) if ident else (),
        )
    ]


def image_bytes(c):
    if POSTGRES:
        return bytes(rows("select png from images where item=?", (c["id"],))[0][0])
    return image_path(c).read_bytes()
