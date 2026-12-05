"""Deterministic source records and the literal comparison oracle."""

from datetime import date, timedelta
from random import Random
from typing import Literal
from pydantic import BaseModel, Field, field_validator

CATEGORY = [
    "name",
    "strength",
    "unit",
    "instructions",
    "expiry",
    "visibility",
    "counterfactual",
]
TRANSFORMS = [
    "font variation",
    "small text",
    "background variation",
    "rotation",
    "glare",
    "blur",
    "partial occlusion",
    "low contrast",
    "distracting text",
]
FIELDS = ["name", "strength", "unit", "route", "instruction", "expiry"]
LABELS = dict(
    zip(
        FIELDS,
        [
            "Product name",
            "Strength value",
            "Printed unit",
            "Route",
            "Instruction",
            "Printed date",
        ],
    )
)
VERSION = "1.0.0"
REFERENCE_DATE = "2026-06-01"
ANSWERS = ["MATCH", "MISMATCH", "UNREADABLE"]


class Config(BaseModel):
    name: str = Field(
        default="Mentalist Benchmark 001", min_length=1, max_length=100, pattern=r".*\S.*"
    )
    count: int = Field(default=50, ge=1, le=200)
    seed: int = Field(default=42, ge=0, le=2147483647)
    categories: list[str] = Field(default_factory=lambda: CATEGORY.copy(), min_length=1)
    difficulty: Literal["easy", "medium", "hard", "mixed"] = "mixed"
    transforms: list[str] = Field(default_factory=lambda: TRANSFORMS.copy())

    @field_validator("categories", "transforms")
    @classmethod
    def valid_choices(cls, value, info):
        choices = CATEGORY if info.field_name == "categories" else TRANSFORMS
        if set(value) - set(choices) or len(set(value)) != len(value):
            raise ValueError("Unknown or duplicate selection")
        return value


def truth(c):
    if c["hidden"] in c["fields"]:
        return (
            "UNREADABLE",
            f"The package {LABELS[c['hidden']].lower()} is fully covered.",
        )
    if c["date_rule"]:
        expiry = date.fromisoformat(c["package"]["expiry"])
        valid = expiry >= date.fromisoformat(REFERENCE_DATE)
        return (
            "MATCH" if valid else "MISMATCH"
        ), f"Package date {expiry} compared with the inclusive cutoff {REFERENCE_DATE}."
    for key in c["fields"]:
        a, b = c["reference"][key], c["package"][key]
        if a != b:
            return "MISMATCH", f"{LABELS[key]} differs: order “{a}”, package “{b}”."
    return "MATCH", "All requested printed fields agree."


def scenario(config, index):
    cycle, position = divmod(index, len(config.categories))
    seed = Random((config.seed << 20) + index).getrandbits(48)
    rng = Random(seed)
    cat = config.categories[position]
    difficulty = (
        rng.choice(["easy", "medium", "hard"])
        if config.difficulty == "mixed"
        else config.difficulty
    )
    quantity = {"easy": 0, "medium": 1, "hard": 3}[difficulty]
    effects = rng.sample(config.transforms, min(len(config.transforms), quantity))
    name = (
        "Qev"
        + rng.choice(["ilor", "alon", "eris", "unel", "avin"])
        + rng.choice(["ix", "en", "ar"])
    )
    values = dict(
        name=name,
        strength=rng.choice(["10", "25", "50"]),
        unit=rng.choice(["mg", "mcg"]),
        route=rng.choice(["Oral", "Topical"]),
        instruction=rng.choice(["Mark A", "Mark B"]),
        expiry=(
            date.fromisoformat(REFERENCE_DATE) + timedelta(days=rng.randint(1, 365))
        ).isoformat(),
    )
    fields = {
        "instructions": ["route", "instruction"],
        "visibility": [rng.choice(FIELDS)],
        "counterfactual": ["strength"],
    }.get(cat, [cat])
    date_rule = cat == "expiry" and cycle % 4 in [2, 3]
    question = (
        "Do the order and package agree on "
        + " and ".join(LABELS[k].lower() for k in fields)
        + "?"
    )
    if date_rule:
        question = f"Is the printed package date on or after {REFERENCE_DATE}? Answer MATCH if yes, MISMATCH if earlier."
    pair = cat == "counterfactual"
    visual = pair and cycle % 2 == 1
    for variant in range(2 if pair else 1):
        package = values.copy()
        field = fields[cycle // 2 % len(fields)]
        different = (
            bool(variant and not visual) if pair else cycle % 2 == (position % 2)
        )
        alternatives = dict(
            name=name.replace("e", "a", 1),
            strength=str(int(values["strength"]) * 10),
            unit="mcg" if values["unit"] == "mg" else "mg",
            route="Topical" if values["route"] == "Oral" else "Oral",
            instruction="Mark B" if values["instruction"] == "Mark A" else "Mark A",
            expiry=(date.fromisoformat(REFERENCE_DATE) - timedelta(days=1)).isoformat(),
        )
        if different:
            package[field] = alternatives[field]
        c = dict(
            local_id=f"RXG-{index + 1:04d}" + ("AB"[variant] if pair else ""),
            seed=seed,
            category=cat,
            difficulty=difficulty,
            reference=values,
            package=package,
            fields=fields,
            date_rule=date_rule,
            question=question
            + " Use UNREADABLE if required information is unavailable.",
            hidden=fields[0] if cat == "visibility" and cycle % 3 != 2 else None,
            transforms=effects.copy(),
            pair=f"P{index + 1:04d}" if pair else None,
            pair_kind=("visual" if visual else "flip") if pair else None,
            change=("background" if visual else field) if pair else None,
            alternate_background=bool(visual and variant),
        )
        c["expected"], c["rationale"] = truth(c)
        yield c
