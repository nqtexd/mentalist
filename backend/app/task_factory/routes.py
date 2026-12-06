import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from .generate import COMMIT, package
from .recipes import RECIPES

router = APIRouter(prefix="/api/factory")


@router.get("/tasks")
def tasks():
    return {
        "repository": "pallets/click",
        "release": "8.3.1",
        "commit": COMMIT,
        "harbor": "0.25.0",
        "validation": json.loads(
            Path(__file__).with_name("validation.json").read_text()
        ),
        "tasks": [
            {"slug": r.slug, "title": r.title, "contract": r.contract} for r in RECIPES
        ],
    }


@router.get("/packages/{slug}")
def download(slug: str):
    if slug not in {"all", *(r.slug for r in RECIPES)}:
        raise HTTPException(404, "Unknown task recipe")
    return Response(
        package(slug),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="mentalist-click-{slug}.zip"'
        },
    )
