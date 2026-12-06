import asyncio
import io
import json
import os
import shutil
import zipfile
from contextlib import asynccontextmanager
from typing import Literal
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from . import store, providers
from .science import Config
from .metrics import metrics
from .worker import Experiment, evaluate
from .reporting import report

from .task_factory.routes import router as factory_router

tasks = set()


@asynccontextmanager
async def lifespan(app):
    store.init()
    yield
    for task in list(tasks):
        task.cancel()
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)


app = FastAPI(title="Mentalist Visual Reliability Lab", lifespan=lifespan)
app.include_router(factory_router)


def one(sql, ident):
    rows = store.rows(sql, (ident,))
    if not rows:
        raise HTTPException(404, "Record not found")
    return rows[0]


def attachment(data, mime, name):
    return Response(
        data,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@app.get("/api/health")
def health():
    counts = store.rows(
        "select (select count(*) from datasets),(select count(*) from runs)"
    )[0]
    return dict(
        status="online",
        database=True,
        directory=store.DATA.is_dir() and os.access(store.DATA, os.W_OK),
        datasets=counts[0],
        runs=counts[1],
    )


@app.get("/api/models")
def models():
    return providers.models()


@app.get("/api/datasets")
def datasets():
    return store.datasets()


@app.post("/api/datasets/generate", status_code=201)
def generate(config: Config):
    return store.generate(config)


@app.get("/api/datasets/{ident}")
def dataset(ident: str):
    return json.loads(one("select meta from datasets where id=?", ident)[0])


@app.get("/api/datasets/{ident}/cases")
def cases(
    ident: str, offset: int = Query(0, ge=0), limit: int = Query(48, ge=1, le=400)
):
    dataset(ident)
    return store.cases(ident)[offset : offset + limit]


@app.get("/api/cases/{ident}")
def case(ident: str):
    row = one("select meta,flagged from cases where id=?", ident)
    return dict(json.loads(row[0]), flagged=bool(row[1]))


@app.get("/api/cases/{ident}/image")
def image(ident: str):
    return Response(store.image_bytes(case(ident)), media_type="image/png")


@app.put("/api/cases/{ident}/review")
def review(ident: str, flagged: bool):
    case(ident)
    with store.db() as conn:
        conn.execute("update cases set flagged=? where id=?", (int(flagged), ident))
    return {"flagged": flagged}


@app.get("/api/datasets/{ident}/export")
def export(ident: str):
    meta = dataset(ident)
    items = store.cases(ident)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for c in items:
            c["image_path"] = "images/" + c["local_id"] + ".png"
            archive.writestr(c["image_path"], store.image_bytes(c))
        archive.writestr(
            "manifest.json", json.dumps(dict(dataset=meta, cases=items), indent=2)
        )
    return attachment(
        out.getvalue(), "application/zip", "mentalist-" + ident[:8] + ".zip"
    )


@app.delete("/api/datasets/{ident}")
def delete(ident: str):
    dataset(ident)
    with store.db() as conn:
        conn.execute("begin immediate")
        if conn.execute("select 1 from runs where dataset=?", (ident,)).fetchone():
            raise HTTPException(409, "This dataset supplies evidence for a saved run.")
        conn.execute("delete from datasets where id=?", (ident,))
    shutil.rmtree(store.DATA / "datasets" / ident, ignore_errors=True)
    return {"deleted": True}


def run_meta(row):
    status, metadata, finished = row
    base = json.loads(metadata)
    return dict(
        base,
        status=status,
        finished=finished,
        metrics=metrics(store.results(base["id"])),
    )


@app.get("/api/evaluations")
def runs():
    return [
        run_meta(r)
        for r in store.rows("select status,meta,finished from runs order by rowid desc")
    ]


@app.get("/api/evaluations/{ident}")
def run(ident: str):
    return run_meta(one("select status,meta,finished from runs where id=?", ident))


@app.post("/api/evaluations", status_code=201)
async def start(config: Experiment):
    if store.HOSTED:
        import math

        batches = math.ceil(config.count / config.concurrency)
        if batches * ((config.retries + 1) * config.timeout + 2**config.retries) > 255:
            raise HTTPException(
                422,
                "Reduce the question count, timeout or retries to fit the hosted run duration.",
            )
    ds = dataset(config.dataset)
    model = next(m for m in models() if m["provider"] == config.provider)
    if not model["configured"]:
        raise HTTPException(
            409, "Configure the provider key and vision model on the backend."
        )
    items = [c for c in store.cases(ds["id"]) if not c["flagged"]][: config.count]
    if len(items) != config.count:
        raise HTTPException(422, "Request exceeds eligible question count.")
    ident = uuid4().hex
    meta = dict(
        id=ident,
        created=store.now(),
        dataset=ds["id"],
        dataset_name=ds["name"],
        name=config.name,
        provider=config.provider,
        model=model["model"],
        config=config.model_dump(),
        planned=[c["id"] for c in items],
    )
    with store.db() as conn:
        conn.execute("begin immediate")
        if conn.execute(
            "select 1 from runs where status in ('running','cancelling')"
        ).fetchone():
            raise HTTPException(409, "An experiment is already active.")
        conn.execute(
            "insert into runs(id,dataset,status,meta,finished) values(?,?,'running',?,null)",
            (ident, ds["id"], json.dumps(meta)),
        )
    if store.HOSTED:
        await evaluate(ident, meta["model"], items, config)
        return run(ident)
    task = asyncio.create_task(evaluate(ident, meta["model"], items, config))
    tasks.add(task)
    task.add_done_callback(tasks.discard)
    return run(ident)


@app.post("/api/evaluations/{ident}/cancel")
def cancel(ident: str):
    run(ident)
    with store.db() as conn:
        conn.execute(
            "update runs set status='cancelling' where id=? and status='running'",
            (ident,),
        )
    return run(ident)


@app.get("/api/evaluations/{ident}/results")
def results(
    ident: str, offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=400)
):
    run(ident)
    return store.results(ident)[offset : offset + limit]


@app.get("/api/analytics/overview")
def overview():
    return dict(
        tasks=sum(d["questions"] for d in datasets()), metrics=metrics(store.results())
    )


@app.get("/api/analytics/failures")
def failures(
    run_id: str = "",
    case_id: str = "",
    model: str = "",
    dataset_id: str = "",
    category: str = "",
    difficulty: str = "",
    outcome: str = "",
    effect: str = "",
    offset: int = Query(0, ge=0),
    limit: int = Query(40, ge=1, le=400),
):
    items = (
        r
        for r in reversed(store.results(run_id))
        if all(
            not val or r[k] == val
            for k, val in dict(
                id=case_id,
                model=model,
                dataset=dataset_id,
                category=category,
                difficulty=difficulty,
                outcome=outcome,
            ).items()
        )
        and (not effect or effect in r["transforms"])
    )
    filtered = list(items)
    return {"total": len(filtered), "items": filtered[offset : offset + limit]}


@app.get("/api/analytics/comparison")
def comparison(ids: str, category: str = "", difficulty: str = ""):
    selected = [run(k) for k in dict.fromkeys(ids.split(","))]
    groups = [
        [
            r
            for r in store.results(s["id"])
            if (not category or r["category"] == category)
            and (not difficulty or r["difficulty"] == difficulty)
        ]
        for s in selected
    ]
    common = set.intersection(
        *[{r["id"] for r in group if r["answer"]} for group in groups]
    )
    return dict(
        shared=len(common),
        different=any(
            set(s["planned"]) != set(selected[0]["planned"]) for s in selected
        ),
        runs=[
            dict(
                id=s["id"],
                model=s["model"],
                name=s["name"],
                metrics=metrics([r for r in g if r["id"] in common]),
                all_metrics=metrics(g),
            )
            for s, g in zip(selected, groups)
        ],
    )


@app.get("/api/reports/{ident}")
def reports(
    ident: str,
    format: Literal["json", "metrics", "failures", "csv", "md", "html"] = "md",
):
    r = run(ident)
    content, mime, ext = report(r, dataset(r["dataset"]), store.results(ident), format)
    folder = store.DATA / "reports" / ident
    folder.mkdir(parents=True, exist_ok=True)
    name = f"mentalist-{ident[:8]}-{format}.{ext}"
    from tempfile import NamedTemporaryFile

    with NamedTemporaryFile(dir=folder, delete=False) as f:
        f.write(content.encode("utf-8"))
    os.replace(f.name, folder / name)
    return attachment(content, mime, name)
