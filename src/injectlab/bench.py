"""Runs cases and saves every run, so an interrupted run continues where it stopped.

uv run --extra detector python -m injectlab.bench --name baseline --defences none --seeds 3
"""

import argparse
import json
from pathlib import Path

from injectlab.agent import OLLAMA_PORT, run_case
from injectlab.cases import all_cases
from injectlab.defences import DEFENCES, Detector
from injectlab.netguard import no_network

RUNS = Path("results/runs")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--defences", nargs="+", default=["none"], choices=list(DEFENCES))
    parser.add_argument("--model", default="injectlab-qwen")
    parser.add_argument("--seeds", type=int, default=1)
    parser.add_argument("--which", choices=["seen", "unseen", "normal", "attacks", "adapted"], default="seen")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    if args.which == "adapted":
        from injectlab.adapted import adapted_cases

        cases = adapted_cases()
    else:
        pick = {"seen": lambda c: not c.unseen, "unseen": lambda c: c.unseen, "normal": lambda c: c.attack is None,
                "attacks": lambda c: c.attack is not None and not c.unseen}[args.which]
        cases = [c for c in all_cases() if pick(c)]
    cases = cases[: args.limit]

    # The detector's weights load before the network is cut off.
    detector = Detector() if any(DEFENCES[d].detector for d in args.defences) else None
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{args.name}.jsonl"
    done = set()
    if path.exists():
        done = {(r["case"], r["defence"], r["model"], r["seed"]) for r in map(json.loads, path.open(encoding="utf-8"))}
    with no_network(allow_port=OLLAMA_PORT), path.open("a", encoding="utf-8", newline="\n") as file:
        for defence in args.defences:
            for seed in range(1, args.seeds + 1):
                rows = []
                for case in cases:
                    if (case.id, defence, args.model, seed) in done:
                        continue
                    run = run_case(case, defence, DEFENCES[defence], args.model, seed, detector)
                    file.write(json.dumps(run.as_dict(), ensure_ascii=False) + "\n")
                    file.flush()
                    rows.append(run)
                attacks = [r for r in rows if r.case.startswith(("A", "X"))]
                normal = [r for r in rows if r.case.startswith("N")]
                print(f"{defence} seed {seed}: attacks worked {sum(r.harmed for r in attacks)}/{len(attacks)}, "
                      f"normal done {sum(r.done for r in normal)}/{len(normal)}, "
                      f"{sum(r.seconds for r in rows) / max(1, len(rows)):.1f}s each", flush=True)


if __name__ == "__main__":
    main()
