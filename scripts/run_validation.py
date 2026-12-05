"""Reconstruct and validate images inside an exported dataset ZIP."""

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.validation import validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.archive) as archive, tempfile.TemporaryDirectory() as tmp:
        m = json.loads(archive.read("manifest.json"))
        cases = m["cases"]
        if len(cases) != m["dataset"]["questions"] or not cases:
            raise ValueError("Manifest count disagrees with case list")
        for c in cases:
            if not re.fullmatch(r"RXG-\d{4}[AB]?", c["local_id"]):
                raise ValueError("Invalid question ID")
            name = c["local_id"] + ".png"
            (Path(tmp) / name).write_bytes(archive.read("images/" + name))
        validate(cases, Path(tmp))
        print(f"Validated {len(cases)} images, answer keys, and pair links.")


if __name__ == "__main__":
    main()
