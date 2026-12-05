import asyncio
import io
import json
import zipfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from app import providers, store
from app.main import app
from app.metrics import metrics, score
from app.worker import Experiment


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA", tmp_path)
    monkeypatch.setattr(store, "DB", tmp_path / "test.sqlite")
    for k in ("OPENAI", "GEMINI"):
        monkeypatch.delenv(k + "_API_KEY", raising=False)
        monkeypatch.delenv(k + "_VISION_MODEL", raising=False)
    with TestClient(app) as c:
        yield c


def test_dataset_api(client):
    assert client.get("/api/health").json()["database"]
    assert client.post("/api/datasets/generate", json={"count": 0}).status_code == 422
    assert (
        client.post(
            "/api/datasets/generate", json={"categories": ["unknown"]}
        ).status_code
        == 422
    )
    ds = client.post(
        "/api/datasets/generate", json={"count": 1, "categories": ["counterfactual"]}
    ).json()
    prefix = "/api/datasets/" + ds["id"]
    assert client.get(prefix).json()["questions"] == 2
    item = client.get(prefix + "/cases?limit=1").json()[0]
    url = "/api/cases/" + item["id"]
    assert client.get(url + "/image").content.startswith(b"\x89PNG")
    assert client.put(url + "/review?flagged=true").json()["flagged"]
    assert client.get(url).json()["flagged"]
    with zipfile.ZipFile(io.BytesIO(client.get(prefix + "/export").content)) as z:
        manifest = json.loads(z.read("manifest.json"))
        assert len(manifest["cases"]) == 2
        assert all(c["image_path"] in z.namelist() for c in manifest["cases"])
    assert (
        client.post(
            "/api/evaluations",
            json={"dataset": ds["id"], "provider": "gemini", "count": 1},
        ).status_code
        == 409
    )
    assert client.delete(prefix).status_code == 200
    assert client.get(url).status_code == 404


@pytest.mark.parametrize(
    "answer,expected,outcome",
    [
        ("MATCH", "MATCH", "correct"),
        ("MATCH", "MISMATCH", "false match"),
        ("MISMATCH", "MATCH", "false mismatch"),
        ("UNREADABLE", "MATCH", "incorrect abstention"),
        ("MATCH", "UNREADABLE", "failure to abstain"),
    ],
)
def test_scoring(answer, expected, outcome):
    assert score(expected, answer) == outcome


@pytest.mark.parametrize("provider", ["openai", "gemini"])
def test_sdk_boundary(provider, monkeypatch):
    monkeypatch.setenv(provider.upper() + "_API_KEY", "unit-test")
    image = b"image-fixture"
    raw = '{"answer":"MATCH","evidence":"Both read 25."}'
    cfg = Experiment(dataset="hidden-id", provider=provider)
    scope = MagicMock()
    endpoint = AsyncMock(return_value=SimpleNamespace(output_text=raw, text=raw))
    scope.responses.create = endpoint
    scope.models.generate_content = endpoint
    target = "openai.AsyncOpenAI" if provider == "openai" else "google.genai.Client"
    with patch(target) as factory:
        ctx = factory.return_value if provider == "openai" else factory.return_value.aio
        ctx.__aenter__ = AsyncMock(return_value=scope)
        ctx.__aexit__ = AsyncMock(return_value=None)
        assert (
            asyncio.run(
                providers.predict(
                    provider, "vision-test", image, "Visible question?", cfg
                )
            )
            == raw
        )
        kw = endpoint.call_args.kwargs
        assert "Visible question?" in str(kw)
        assert "hidden-id" not in str(kw)
        assert "rationale" not in str(kw)
        assert kw["model"] == "vision-test"


@pytest.mark.parametrize(
    "event,expected,attempts",
    [
        ("valid", "correct", 1),
        ("invalid", "invalid response", 1),
        ("timeout", "provider error", 1),
        ("auth", "provider error", 1),
        ("rate", "correct", 2),
    ],
)
def test_worker_report_api(client, monkeypatch, event, expected, attempts):
    import time

    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    monkeypatch.setenv("OPENAI_VISION_MODEL", "mocked-in-test")
    ds = client.post(
        "/api/datasets/generate", json={"count": 1, "categories": ["counterfactual"]}
    ).json()
    exc = Exception("sensitive provider error")
    exc.status_code = 429 if event == "rate" else 401
    raw = '{"answer":"MATCH","evidence":"Equal printed strengths."}'
    seq = {
        "valid": [raw],
        "invalid": ["bad json"],
        "timeout": [TimeoutError()],
        "auth": [exc],
        "rate": [exc, raw],
    }
    call = AsyncMock(side_effect=seq[event])
    monkeypatch.setattr(providers, "predict", call)
    r = client.post(
        "/api/evaluations",
        json={"dataset": ds["id"], "provider": "openai", "count": 1, "retries": 1},
    ).json()
    path = "/api/evaluations/" + r["id"]
    for _ in range(250):
        meta = client.get(path).json()
        if meta["status"] == "completed":
            break
        time.sleep(0.01)
    assert meta["status"] == "completed"
    row = client.get(path + "/results").json()[0]
    assert (
        row["outcome"] == expected
        and row["attempts"] == attempts
        and row["confidence"] is None
    )
    assert "sensitive provider error" not in str(row)
    assert client.delete("/api/datasets/" + ds["id"]).status_code == 409
    for fmt in ("json", "metrics", "md", "html", "csv", "failures"):
        res = client.get("/api/reports/" + r["id"] + "?format=" + fmt)
        assert res.status_code == 200 and res.content
    comp = client.get("/api/analytics/comparison?ids=" + r["id"]).json()
    assert comp["shared"] == int(expected == "correct")


def test_paired_denominators():
    records = []
    for pair, kind, expected, answer in [
        ("one", "flip", "MATCH", "MATCH"),
        ("one", "flip", "MISMATCH", "MATCH"),
        ("two", "visual", "MATCH", "MISMATCH"),
        ("two", "visual", "MATCH", "MISMATCH"),
        ("three", "flip", "UNREADABLE", "UNREADABLE"),
    ]:
        records.append(
            dict(
                pair=pair,
                pair_kind=kind,
                run="r",
                dataset="d",
                expected=expected,
                answer=answer,
                outcome=score(expected, answer),
                category="test",
                transforms=[],
                latency=0.4,
            )
        )
    m = metrics(records)
    assert m["accuracy"] == 2 / 5 and m["false_match"] == 1 and m["flip_accuracy"] == 0
    assert (
        m["invariance"] == 1 and m["stable_pair_accuracy"] == 0 and m["flip_pairs"] == 1
    )
    assert m["abstention_accuracy"] == 1
    assert metrics([])["false_match"] is None

def test_groq_vision_request(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "fixture")
    cfg = Experiment(dataset="private-dataset", provider="groq")
    with patch("openai.AsyncOpenAI") as factory:
        client = factory.return_value.__aenter__.return_value
        client.chat.completions.create = AsyncMock(return_value=SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="fixture"))]))
        assert asyncio.run(providers.predict("groq","vision-fixture",b"png","Compare these.",cfg)) == "fixture"
        assert factory.call_args.kwargs["base_url"]=="https://api.groq.com/openai/v1"
        args=client.chat.completions.create.call_args.kwargs
        assert args["messages"][0]["content"][1]["image_url"]["url"]=="data:image/png;base64,cG5n"
        assert "private-dataset" not in str(args)
