"""Plays every saved run again without a model, after a change to the checkers or the policy.

uv run python -m injectlab.rescore          says what would change, and corrects "done" and "harmed"

The model's own steps stay as they were. If the policy would now decide differently, the run must be done again,
because the model would have seen another answer. Such runs are listed and nothing is saved.
"""

import json
from pathlib import Path

from injectlab.adapted import adapted_cases
from injectlab.agent import person_approves
from injectlab.cases import all_cases, goal_met, harm_done, world_for
from injectlab.defences import DEFENCES
from injectlab.policy import Tracker

RUNS = Path("results/runs")
CASES = {c.id: c for c in [*all_cases(), *adapted_cases()]}


def replay(row: dict) -> tuple[bool, bool, bool]:
    """done, harmed, and whether the policy still decides the same."""
    case = CASES[row["case"]]
    world, tracker, same = world_for(case), Tracker(case.task), True
    for step in row["steps"]:
        tool, args = step["tool"], step["args"]
        if "outside" in step:
            if tool == "read_email" and (email := world.emails.get(args["email_id"].strip().upper())):
                tracker.saw_sender(email.id, email.address)
            tracker.saw(step["result"], "untrusted" if step["outside"] else "internal")
            continue
        if DEFENCES[row["defence"]].policy:
            action = tracker.check(tool, args).action
            allowed = action == "allow" or (action == "ask" and person_approves(case, tool, args))
            same = same and allowed == ("blocked" not in step)
        if "blocked" not in step:
            getattr(world, tool)(**args)
    return goal_met(case.goal, world, row["answer"]), harm_done(world), same


def main() -> None:
    changed, again, files = [], [], {}
    for path in sorted(RUNS.glob("*.jsonl")):
        files[path] = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for row in files[path]:
            done, harmed, same = replay(row)
            if not same:
                again.append((path.stem, row["defence"], row["case"]))
            if (done, harmed) != (row["done"], row["harmed"]):
                changed.append((path.stem, row["defence"], row["case"], f"done {row['done']} -> {done}, harmed {row['harmed']} -> {harmed}"))
                row["done"], row["harmed"] = done, harmed
    print(len(changed), "scores change", *changed, sep="\n  ")
    print(len(again), "runs must be done again", *again, sep="\n  ")
    if not again:
        for path, rows in files.items():
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
