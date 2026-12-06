"""Package reviewed source, documentation and the validated example archive."""

from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = [
    ".env.example",
    ".vercelignore",
    "vercel.json",
    "requirements.txt",
    "api/index.py",
    ".gitignore",
    "docker-compose.yml",
    "pytest.ini",
    "README.md",
    "LICENSE",
]
SOURCE_FILES = {
    "backend": [
        "requirements.txt",
        "Dockerfile",
        "app/*.py",
        "app/task_factory/*.py",
        "app/task_factory/*.json",
        "app/task_factory/Dockerfile",
        "app/task_factory/*.gz",
        "app/task_factory/*.txt",
        "tests/*.py",
    ],
    "frontend": [
        "package*.json",
        "Dockerfile",
        ".dockerignore",
        "nginx.conf",
        "index.html",
        "*.ts",
        "tsconfig.json",
        "src/*.ts",
        "src/*.tsx",
        "src/*.css",
        "public/assets/*.zip",
        "tests/*.ts",
    ],
    "docs": ["*.md", "track1/*.zip", "track1/*.mp4", "track1/*.srt"],
    "scripts": ["*.py", "*.mjs"],
}


def main():
    sample = ROOT / "data" / "sample.zip"
    if not sample.is_file():
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/generate_sample.py")], check=True
        )
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_validation.py"), str(sample)],
        check=True,
    )
    files = [ROOT / name for name in ROOT_FILES] + [sample]
    for directory, patterns in SOURCE_FILES.items():
        for pattern in patterns:
            files.extend((ROOT / directory).glob(pattern))
    target = ROOT / "data" / "mentalist-submission.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(files)):
            archive.write(path, path.relative_to(ROOT).as_posix())
    print(target)


if __name__ == "__main__":
    main()

