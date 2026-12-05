from collections import defaultdict
from datetime import date
from pathlib import Path
from PIL import Image, ImageChops
from .science import CATEGORY, FIELDS, truth
from .render import render, SIZE


def validate(cases, folder: Path):
    seen, pairs = set(), defaultdict(list)
    for c in cases:
        ident = c["local_id"]
        if ident in seen or not c["fields"] or not c["question"]:
            raise ValueError("Invalid or duplicated question")
        seen.add(ident)
        if c["category"] not in CATEGORY or not set(c["fields"]) <= set(FIELDS):
            raise ValueError("Unknown task family or critical field")
        if c["hidden"] is not None and (
            c["category"] != "visibility" or c["hidden"] not in c["fields"]
        ):
            raise ValueError("Invalid visibility target")
        if (c["category"] == "counterfactual") != bool(c["pair"]):
            raise ValueError("Missing or unexpected pair identifier")
        for side in ("reference", "package"):
            if set(c[side]) != set(FIELDS) or not all(c[side].values()):
                raise ValueError("Incomplete source")
            date.fromisoformat(c[side]["expiry"])
        answer, rationale = truth(c)
        if c["expected"] != answer:
            raise ValueError("Answer key disagrees with structured source")
        if c["rationale"] != rationale:
            raise ValueError("Rationale disagrees with structured source")
        expected, boxes = render(c)
        if boxes != c["boxes"] or any(
            not (0 <= x < X <= SIZE[0] and 0 <= y < Y <= SIZE[1])
            for x, y, X, Y in boxes.values()
        ):
            raise ValueError("Critical field geometry is invalid")
        with Image.open(folder / (ident + ".png")) as actual:
            if (
                actual.size != SIZE
                or ImageChops.difference(actual.convert("RGB"), expected).getbbox()
            ):
                raise ValueError("Rendered evidence disagrees with source")
        if c["pair"]:
            pairs[c["pair"]].append(c)
    for items in pairs.values():
        if len(items) != 2:
            raise ValueError("Incomplete pair")
        a, b = items
        changed = [k for k in FIELDS if a["package"][k] != b["package"][k]]
        visual = a["pair_kind"] == "visual"
        if (
            any(
                a[k] != b[k]
                for k in (
                    "seed",
                    "reference",
                    "fields",
                    "question",
                    "transforms",
                    "difficulty",
                    "pair_kind",
                    "change",
                    "hidden",
                )
            )
            or changed != ([] if visual else [a["change"]])
            or (a["expected"] == b["expected"]) != visual
            or (a["alternate_background"] != b["alternate_background"]) != visual
        ):
            raise ValueError("Invalid controlled pair")
