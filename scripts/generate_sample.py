"""Generate and export an isolated reproducibility sample using the normal pipeline."""

import argparse
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "sample.zip")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATA_DIR"] = tmp
        os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(tmp) / "sample.sqlite3")
        from fastapi.testclient import TestClient
        from app.main import app

        with TestClient(app) as client:
            r = client.post(
                "/api/datasets/generate",
                json={
                    "name": "Mentalist reproducibility sample",
                    "seed": 42,
                    "count": 20,
                },
            )
            r.raise_for_status()
            dataset = r.json()
            archive = client.get("/api/datasets/" + dataset["id"] + "/export")
            archive.raise_for_status()
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_bytes(archive.content)
            print(f"{dataset['questions']} validated questions -> {args.out}")


if __name__ == "__main__":
    main()
