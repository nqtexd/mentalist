import asyncio
import threading
import time
from fastapi.testclient import TestClient
from app import providers, store
from app.main import app


def wait_for(client, ident, status):
    for _ in range(200):
        run = client.get("/api/evaluations/" + ident).json()
        if run["status"] == status:
            return run
        time.sleep(0.015)
    raise AssertionError(f"Run did not reach {status}")


def test_cancel_preserves_inflight_and_stops_dispatch(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA", tmp_path)
    monkeypatch.setattr(store, "DB", tmp_path / "runs.sqlite")
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    monkeypatch.setenv("GEMINI_VISION_MODEL", "test-only")
    entered, release = threading.Event(), threading.Event()

    async def predict(*args):
        entered.set()
        while not release.is_set():
            await asyncio.sleep(0.01)
        return '{"answer":"MATCH","evidence":"Same text","confidence":1.0}'

    monkeypatch.setattr(providers, "predict", predict)
    with TestClient(app) as client:
        ds = client.post("/api/datasets/generate", json={"count": 4}).json()
        config = dict(dataset=ds["id"], provider="gemini", count=4, concurrency=1)
        ident = client.post("/api/evaluations", json=config).json()["id"]
        assert entered.wait(2)
        assert client.post("/api/evaluations", json=config).status_code == 409
        assert (
            client.post("/api/evaluations/" + ident + "/cancel").json()["status"]
            == "cancelling"
        )
        release.set()
        run = wait_for(client, ident, "cancelled")
        assert run["metrics"]["attempted"] == 1
        assert run["metrics"]["high_confidence_false_matches"] == 1
        with store.db() as conn:
            conn.execute("update runs set status='running' where id=?", (ident,))
    with TestClient(app) as client:
        run = client.get("/api/evaluations/" + ident).json()
        assert run["status"] == "interrupted" and run["metrics"]["attempted"] == 1


def test_shared_ids_filter_including_invalid_output(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA", tmp_path)
    monkeypatch.setattr(store, "DB", tmp_path / "runs.sqlite")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    monkeypatch.setenv("OPENAI_VISION_MODEL", "fixture")
    answers = iter(
        [
            '{"answer":"MATCH","evidence":"Seen"}',
            "invalid",
            '{"answer":"MISMATCH","evidence":"Different"}',
            '{"answer":"MATCH","evidence":"Seen"}',
        ]
    )

    async def predict(*args):
        return next(answers)

    monkeypatch.setattr(providers, "predict", predict)
    with TestClient(app) as client:
        ds = client.post("/api/datasets/generate", json={"count": 3}).json()
        ids = []
        for count in (1, 3):
            run = client.post(
                "/api/evaluations",
                json=dict(dataset=ds["id"], provider="openai", count=count),
            ).json()
            ids.append(run["id"])
            wait_for(client, run["id"], "completed")
        comp = client.get(
            "/api/analytics/comparison", params={"ids": ",".join(ids)}
        ).json()
        assert comp["different"] and comp["shared"] == 0
        assert comp["runs"][1]["all_metrics"]["invalid"] == 1
        assert comp["runs"][0]["metrics"]["accuracy"] is None
