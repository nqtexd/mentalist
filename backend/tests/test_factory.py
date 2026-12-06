from io import BytesIO
from pathlib import Path
import json
import tarfile
import tomllib
import zipfile
from fastapi.testclient import TestClient
from app.main import app
from app.task_factory.generate import COMMIT


def test_hosted_factory_builds_five_clean_harbor_tasks():
    client = TestClient(app)
    tasks = client.get("/api/factory/tasks").json()["tasks"]
    assert len(tasks) == 5
    response = client.get("/api/factory/packages/all")
    assert response.status_code == 200
    with zipfile.ZipFile(BytesIO(response.content)) as archive:
        for task in tasks:
            root = task["slug"] + "/"
            metadata = tomllib.loads(archive.read(root + "task.toml").decode())
            assert metadata["metadata"]["base_commit"] == COMMIT
            assert len(json.loads(archive.read(root + "tests/fail_to_pass.json"))) >= 4
            assert json.loads(archive.read(root + "tests/pass_to_pass.json"))
            assert b"git apply" in archive.read(root + "solution/solve.sh")
            with tarfile.open(
                fileobj=BytesIO(archive.read(root + "environment/source.tar.gz"))
            ) as tree:
                assert "tests/test_types.py" in tree.getnames()
                assert not any(n.startswith("solution/") for n in tree.getnames())
    assert client.get("/api/factory/packages/unknown").status_code == 404

