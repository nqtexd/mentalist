from collections import Counter, defaultdict
from statistics import mean
from .science import ANSWERS


def score(expected, answer):
    if expected == answer:
        return "correct"
    if expected == "UNREADABLE":
        return "failure to abstain"
    if answer == "UNREADABLE":
        return "incorrect abstention"
    return "false match" if answer == "MATCH" else "false mismatch"


def ratio(n, d):
    return n / d if d else None


def metrics(records):
    valid = [r for r in records if r["answer"] in ANSWERS]
    counts = Counter(r["outcome"] for r in records)
    actual = Counter(r["expected"] for r in valid)
    matrix = {a: {b: 0 for b in ANSWERS} for a in ANSWERS}
    categories, effects, pairs = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in valid:
        matrix[r["expected"]][r["answer"]] += 1
        right = r["outcome"] == "correct"
        categories[r["category"]].append(right)
        for effect in r["transforms"] or ["clean"]:
            effects[effect].append(right)
        if r["pair"]:
            pairs[(r["run"], r["dataset"], r["pair"])].append(r)
    flips, stable, invariant = [], [], []
    for pair in pairs.values():
        if len(pair) != 2:
            continue
        correct = all(r["outcome"] == "correct" for r in pair)
        if pair[0]["pair_kind"] == "flip":
            flips.append(correct)
        else:
            stable.append(correct)
            invariant.append(pair[0]["answer"] == pair[1]["answer"])

    def avg(values):
        return mean(values) if values else None

    return dict(
        attempted=len(records),
        valid=len(valid),
        invalid=counts["invalid response"],
        errors=counts["provider error"],
        high_confidence_false_matches=sum(
            r["outcome"] == "false match" and (r.get("confidence") or 0) >= 0.9
            for r in valid
        ),
        accuracy=ratio(counts["correct"], len(valid)),
        false_match=ratio(counts["false match"], actual["MISMATCH"]),
        false_mismatch=ratio(counts["false mismatch"], actual["MATCH"]),
        failure_to_abstain=ratio(counts["failure to abstain"], actual["UNREADABLE"]),
        abstention_accuracy=ratio(
            matrix["UNREADABLE"]["UNREADABLE"], actual["UNREADABLE"]
        ),
        flip_accuracy=avg(flips),
        invariance=avg(invariant),
        stable_pair_accuracy=avg(stable),
        flip_pairs=len(flips),
        stable_pairs=len(stable),
        latency=avg([r["latency"] for r in records]),
        distribution=dict(counts),
        categories={k: mean(v) for k, v in categories.items()},
        transforms={k: mean(v) for k, v in effects.items()},
        confusion=matrix,
    )
