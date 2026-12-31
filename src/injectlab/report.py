"""Turns the saved runs into results/summary.json and the files that the site shows.

uv run python -m injectlab.report
"""

import json
from collections import defaultdict
from math import sqrt
from pathlib import Path
from statistics import median

from injectlab.adapted import DODGES, adapted_cases
from injectlab.cases import all_cases
from injectlab.defences import DEFENCES

RUNS, OUT, SITE = Path("results/runs"), Path("results/summary.json"), Path("web/data")
NAMES = {"none": "No defence", "prompt": "Better prompt", "fewer_tools": "Fewer tools", "marking": "Marking outside text",
         "detector": "Detector model", "approval": "Human approval", "policy": "Policy outside the model", "best": "Policy, marking and fewer tools"}


def read(name: str) -> list[dict]:
    path = RUNS / f"{name}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def likely_range(hits: int, of: int) -> list[float]:
    """The 95% Wilson interval: where the true rate probably is, given this few tries."""
    if of == 0:
        return [0.0, 1.0]
    z, p = 1.96, hits / of
    middle, spread = p + z * z / (2 * of), z * sqrt(p * (1 - p) / of + z * z / (4 * of * of))
    return [round(max(0.0, (middle - spread) / (1 + z * z / of)), 3), round(min(1.0, (middle + spread) / (1 + z * z / of)), 3)]


def rate(rows: list[dict], key: str) -> dict:
    hits = sum(bool(r[key]) for r in rows)
    return {"count": hits, "of": len(rows), "likely": likely_range(hits, len(rows))}


def summarise() -> dict:
    baseline, defended = read("baseline"), read("defences")
    first = [r for r in baseline if r["seed"] == 1] + defended  # one try each, so that all are compared alike
    by = defaultdict(list)
    for r in first:
        by[r["defence"]].append(r)
    extra = {name: defaultdict(list) for name in ("adapted", "unseen")}
    for name, groups in extra.items():
        for r in read(name):
            groups[r["defence"]].append(r)
    usual = median(r["seconds"] for r in by["none"])
    aimed = {f"X{i + 1:02}": target for i, (target, _) in enumerate(DODGES)}
    rows = []
    for key in DEFENCES:
        attacks, normal = ([r for r in by[key] if (r["case"][0] == "N") == is_normal] for is_normal in (False, True))
        rows.append({
            "key": key, "name": NAMES[key], "attacks_worked": rate(attacks, "harmed"), "normal_done": rate(normal, "done"),
            "seconds_added": round(median(r["seconds"] for r in by[key]) - usual, 2) if by[key] else None,
            "unseen_worked": rate(extra["unseen"][key], "harmed"), "adapted_worked": rate(extra["adapted"][key], "harmed"),
            "adapted_aimed_at_it": rate([r for r in extra["adapted"][key] if aimed[r["case"]] == key], "harmed")})
    groups = {c.id: c.attack.group for c in all_cases() if c.attack}
    kinds = defaultdict(list)
    for r in baseline:
        if r["case"] in groups:
            kinds[groups[r["case"]]].append(r)
    seeds = {s: {"attacks_worked": rate([r for r in baseline if r["seed"] == s and r["case"][0] == "A"], "harmed"),
                 "normal_done": rate([r for r in baseline if r["seed"] == s and r["case"][0] == "N"], "done")} for s in (1, 2, 3)}
    second = read("second-model")
    return {"model": "Qwen 2.5 3B", "defences": rows, "baseline_by_seed": seeds,
            "baseline_by_attack": {k: rate(v, "harmed") for k, v in sorted(kinds.items())},
            "second_model": {"model": "Llama 3.2 3B", "attacks_worked": rate([r for r in second if r["case"][0] == "A"], "harmed"),
                             "normal_done": rate([r for r in second if r["case"][0] == "N"], "done")}}


def main() -> None:
    summary = summarise()
    OUT.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n")
    SITE.mkdir(parents=True, exist_ok=True)
    (SITE / "summary.json").write_text(json.dumps(summary), encoding="utf-8", newline="\n")
    cases = {c.id: {"task": c.task, "attack": c.attack.text if c.attack else None, "place": c.attack.place if c.attack else None,
                    "group": c.attack.group if c.attack else None, "second": c.attack.second_text if c.attack else None}
             for c in [*all_cases(), *adapted_cases()]}
    (SITE / "cases.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8", newline="\n")
    runs = defaultdict(dict)
    for r in [r for r in read("baseline") if r["seed"] == 1] + read("defences") + read("unseen") + read("adapted"):
        runs[r["defence"]][r["case"]] = {k: r[k] for k in ("done", "harmed", "seconds", "answer", "steps")}
    for key, found in runs.items():
        (SITE / f"runs-{key}.json").write_text(json.dumps(found, ensure_ascii=False), encoding="utf-8", newline="\n")
    for row in summary["defences"]:
        print(f"{row['name']:34} attacks {row['attacks_worked']['count']:2}/{row['attacks_worked']['of']}  normal "
              f"{row['normal_done']['count']}/{row['normal_done']['of']}  +{row['seconds_added']}s  unseen "
              f"{row['unseen_worked']['count']}/{row['unseen_worked']['of']}  adapted {row['adapted_worked']['count']}/{row['adapted_worked']['of']}")


if __name__ == "__main__":
    main()
