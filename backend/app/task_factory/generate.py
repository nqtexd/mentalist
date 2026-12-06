"""Build five independent Harbor packages from an unmodified Click release checkout."""

import argparse
import ast
import difflib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile
import tarfile
from io import BytesIO
from .recipes import RECIPES

COMMIT = "1d038f270701498433cb432f54db89f95f07a845"
HERE = Path(__file__).resolve().parent


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf8", newline="\n")


def source_patch(repo, recipe):
    module = f"src/click/{recipe.module}.py"
    paths = [module]
    if recipe.module != "testing":
        paths.append("src/click/__init__.py")
    changes = []
    for name in paths:
        old = (repo / name).read_text(encoding="utf8")
        if recipe.symbol in old:
            raise ValueError(f"{recipe.symbol} already exists in {name}")
        if name == module:
            new = old.rstrip() + "\n\n" + recipe.implementation.rstrip() + "\n"
        else:
            marker = "from .core import Argument as Argument"
            new = old.replace(
                marker,
                f"from .{recipe.module} import {recipe.symbol} as {recipe.symbol}\n"
                + marker,
                1,
            )
        ast.parse(new)
        changes.extend(
            difflib.unified_diff(
                old.splitlines(True), new.splitlines(True), "a/" + name, "b/" + name
            )
        )
    return "".join(changes)


def build(repo, destination):
    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(repo), *args], text=True
        ).strip()

    if git("rev-parse", "HEAD") != COMMIT or git("status", "--porcelain"):
        raise ValueError(f"Use a clean pallets/click checkout at {COMMIT}")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "source.tar.gz"
        subprocess.run(
            [
                "git",
                "-c",
                "core.autocrlf=false",
                "-C",
                str(repo),
                "archive",
                "--format=tar.gz",
                "--output",
                str(source),
                COMMIT,
            ],
            check=True,
        )
        materialize(repo, destination, source, RECIPES)


def materialize(repo, destination, source, recipes):
    destination.mkdir(parents=True, exist_ok=True)
    test_module = "tests/test_types.py"
    regression_ids = [
        test_module + "::" + fn.name
        for fn in ast.parse((repo / test_module).read_text(encoding="utf8")).body
        if isinstance(fn, ast.FunctionDef)
        and fn.name.startswith("test_")
        and not fn.decorator_list
        and not fn.args.args
    ]
    if not regression_ids:
        raise ValueError("No regression witnesses discovered")
    for recipe in recipes:
        task = destination / recipe.slug
        if task.exists():
            raise FileExistsError(f"Use a fresh output directory: {task}")
        write(
            task / "instruction.md",
            f"# {recipe.title}\n\nImplement this feature in the supplied Click checkout at /workspace.\n\n{recipe.contract}\n\nPreserve existing public behavior and pass the repository test suite.",
        )
        write(
            task / "task.toml",
            f"""schema_version = "1.4"
[task]
name = "mentalist/{recipe.slug}"
version = "1.0.0"
description = "{recipe.title}"
[metadata]
repository = "https://github.com/pallets/click"
base_commit = "{COMMIT}"
license = "BSD-3-Clause"
factory = "mentalist-click-v1"
[agent]
timeout_sec = 900
[verifier]
timeout_sec = 180
[environment]
build_timeout_sec = 600
""",
        )
        write(task / "solution/feature.patch", source_patch(repo, recipe))
        write(
            task / "solution/solve.sh",
            "#!/bin/bash\nset -eu\ncd /workspace\ngit apply /solution/feature.patch",
        )
        tests = (
            "import pytest\nimport click\nfrom click.testing import CliRunner\n"
            + recipe.tests
        )
        write(task / "tests/test_feature.py", tests)
        ids = [
            "/tests/test_feature.py::" + fn.name
            for fn in ast.parse(tests).body
            if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")
        ]
        write(task / "tests/fail_to_pass.json", json.dumps(ids, indent=2))
        write(task / "tests/pass_to_pass.json", json.dumps(regression_ids, indent=2))
        write(
            task / "tests/test.sh",
            "#!/bin/bash\nset -eu\ncd /workspace\npython /tests/grade.py",
        )
        shutil.copyfile(HERE / "grade.py", task / "tests/grade.py")
        env = task / "environment"
        env.mkdir()
        shutil.copyfile(HERE / "Dockerfile", env / "Dockerfile")
        shutil.copyfile(source, env / "source.tar.gz")
        print(recipe.slug)


def package(slug):
    recipes = [r for r in RECIPES if slug in ("all", r.slug)]
    if not recipes:
        raise KeyError(slug)
    source = HERE / "click-8.3.1.tar.gz"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        files = {"tests/test_types.py", "src/click/__init__.py"} | {
            f"src/click/{r.module}.py" for r in recipes
        }
        with tarfile.open(source, "r:gz") as archive:
            for name in files:
                target = root / "checkout" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.extractfile(name).read())
        output = root / "tasks"
        materialize(root / "checkout", output, source, recipes)
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as bundle:
            for path in sorted(output.rglob("*")):
                if path.is_file():
                    bundle.write(path, path.relative_to(output))
        return buf.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.repo.resolve(), args.destination.resolve())

