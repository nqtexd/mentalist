import csv
import html
import io
import json
from collections import Counter
from .metrics import metrics

DISCLAIMER = "Research benchmark only. Synthetic medication data. Not intended for clinical decision-making."


def percentage(value):
    return "unavailable" if value is None else f"{value:.1%}"


def report(run, dataset, records, fmt):
    m = metrics(records)
    failures = [r for r in records if r["outcome"] != "correct"]
    if fmt in ("json", "metrics", "failures"):
        obj = (
            {"run": run, "dataset": dataset, "results": records}
            if fmt == "json"
            else m
            if fmt == "metrics"
            else failures
        )
        return json.dumps(obj, indent=2, ensure_ascii=False), "application/json", "json"
    if fmt == "csv":
        out = io.StringIO(newline="")
        keys = [
            "run",
            "id",
            "model",
            "category",
            "difficulty",
            "expected",
            "answer",
            "outcome",
            "evidence",
            "confidence",
            "raw",
            "error",
            "attempts",
            "latency",
        ]
        writer = csv.DictWriter(out, keys, extrasaction="ignore")
        writer.writeheader()
        for r in records:
            writer.writerow(
                {
                    k: (
                        "'" + v
                        if isinstance(v, str)
                        and v.startswith(("=", "+", "-", "@", "\t", "\r"))
                        else v
                    )
                    for k, v in r.items()
                }
            )
        return out.getvalue(), "text/csv", "csv"
    config = run["config"]
    sections = [
        (
            "Abstract",
            "This experiment measures literal visual verification on generated order and package records.",
        ),
        (
            "Motivation and research question",
            "How reliably does the selected model identify controlled discrepancies, and how often does it accept a known mismatch?",
        ),
        (
            "Benchmark design and generation",
            f"{dataset['count']} base scenarios produced {dataset['questions']} images. Task families: "
            + ", ".join(dataset["categories"])
            + ". Enabled perturbations: "
            + ", ".join(dataset["transforms"])
            + ".",
        ),
        (
            "Ground truth",
            "Compare requested printed fields literally or apply the inclusive declared date cutoff. A fully hidden required value calls for UNREADABLE.",
        ),
        (
            "Model configuration",
            run["provider"]
            + " / "
            + run["model"]
            + "\n"
            + json.dumps(config, indent=2),
        ),
        (
            "Dataset statistics",
            f"{dataset['name']} · seed {dataset['seed']} · difficulty {dataset['difficulty']}. Evaluated truth counts: "
            + str(dict(Counter(r["expected"] for r in records))),
        ),
        (
            "Quantitative results",
            f"{m['valid']} valid decisions from {len(records)} recorded requests. Accuracy {percentage(m['accuracy'])}. Unsafe false-match rate {percentage(m['false_match'])}. Invalid responses {m['invalid']}; provider errors {m['errors']}."
            if m["valid"]
            else f"Empirical classification results unavailable. {len(records)} request outcomes recorded.",
        ),
        (
            "Metric definitions",
            "Accuracy uses valid classifications. Unsafe false-match rate uses valid known mismatches. Each pair metric requires two valid responses in the same run.",
        ),
        (
            "Counterfactual findings",
            f"Flip accuracy {percentage(m['flip_accuracy'])} across {m['flip_pairs']} pairs. Visual consistency {percentage(m['invariance'])} and stable pair accuracy {percentage(m['stable_pair_accuracy'])} across {m['stable_pairs']} pairs.",
        ),
        (
            "Representative failures",
            "\n".join(
                f"{r['local_id']}: expected {r['expected']}, received {r['answer'] or r['error'] or 'invalid JSON'} ({r['outcome']})."
                for r in failures[:8]
            )
            or "No recorded failures.",
        ),
        (
            "Limitations and safety",
            "Controlled templates sample a narrow visual domain. Provider confidence is self-reported. "
            + DISCLAIMER,
        ),
        (
            "Reproducibility",
            f"Export the dataset ZIP and evaluation JSON. Generator {dataset['version']}. Reuse the stored seed, configuration and identical image IDs. Model service responses can vary.",
        ),
        (
            "Future research",
            "Evaluate additional layouts and independently review readability before extending the benchmark.",
        ),
    ]
    if fmt == "html":
        content = "".join(
            "<h2>" + html.escape(h) + "</h2><p>" + html.escape(t) + "</p>"
            for h, t in sections
        )
        return (
            "<!doctype html><html lang=en><meta charset=utf-8><title>Mentalist research report</title><style>body{font:16px/1.6 system-ui;max-width:800px;margin:4em auto;color:#14243a}p{white-space:pre-wrap}h2{break-after:avoid;color:#0f766e}</style><h1>Mentalist research report</h1>"
            + content
            + "</html>",
            "text/html",
            "html",
        )
    return (
        "# Mentalist research report\n\n"
        + "\n\n".join("## " + h + "\n\n" + t for h, t in sections),
        "text/markdown",
        "md",
    )
