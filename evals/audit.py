"""Grader eval audit: guess floors and paired sign tests over the saved runs. No model calls, except `probe`.

.venv/Scripts/python -m evals.audit            # the saved runs
.venv/Scripts/python -m evals.audit probe      # the grader on probe_set.md (needs Ollama)
"""
import json
import sys
from collections import Counter
from math import comb

from evals.grader_eval import HERE, corrected_ok, parse, prompt
from mbxchat.practice import grade

BASE = "gemma4_e4b"
SCORES = {
    "verdict": lambda i, o: o.get("verdict") == i["verdict"],
    "flag": lambda i, o: (o.get("verdict") == "correct") == (i["verdict"] == "correct"),
    "correction": corrected_ok,
}


def sign_test(a: int, b: int) -> float:
    """Two-sided exact p for a items won by one side and b by the other; ties are dropped."""
    n = a + b
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(a, b) + 1)) / 2**n) if n else 1.0


def split(item: dict) -> str:
    """Change prompts against `tune` only; report `confirm` once. By id, so new items never move old ones."""
    return "tune" if int(item["id"][1:]) % 2 else "confirm"


def floors(items: list[dict]) -> dict:
    """Scores of graders that never read the answer (or, for copy, never change it)."""
    def common(key):
        return {g: Counter(i["verdict"] for i in items if i[key] == g).most_common(1)[0][0]
                for g in {i[key] for i in items}}
    by_group, by_task = common("group"), common("task")
    guesses = {f"always {v}": lambda i, v=v: v for v in ("correct", "minor", "wrong")}
    guesses["most common per task"] = lambda i: by_task[i["task"]]
    guesses["most common per group (hidden from the grader)"] = lambda i: by_group[i["group"]]
    return {n: {k: sum(f(i, {"verdict": g(i), "corrected": i["answer"]}) for i in items) for k, f in SCORES.items()}
           for n, g in guesses.items()}


def probe() -> None:
    """Correct answers worded differently from the set's: every flag is a false alarm."""
    items = parse((HERE / "probe_set.md").read_text(encoding="utf-8"), pending=True)
    out = [{"id": i["id"]} | grade(prompt(i), i["answer"]).model_dump() for i in items]
    (HERE / "results" / "probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    flagged = [(i, o) for i, o in zip(items, out) if o["verdict"] != "correct"]
    print(f"flagged {len(flagged)}/{len(items)}")
    for i, o in flagged:
        print(f"  {i['id']} {o['verdict']}: {i['answer']} -> {o['corrected']} | {o['note']}")


def main() -> None:
    items = parse((HERE / "grader_set.md").read_text(encoding="utf-8"))
    print(f"n={len(items)}", dict(Counter(i["verdict"] for i in items)))
    for g in dict.fromkeys(i["group"] for i in items):
        print(f"  {g}: {dict(Counter(i['verdict'] for i in items if i['group'] == g))}")
    print("floors:")
    for name, s in floors(items).items():
        print(f"  {name}: {s}")
    runs = {p.stem.removeprefix("grader-"): {r["id"]: r for r in json.loads(p.read_text(encoding="utf-8"))}
            for p in sorted((HERE / "results").glob("grader-*.json")) if not p.stem.endswith("-pending")}
    for part in (None, "tune", "confirm"):
        sub_items = [i for i in items if part in (None, split(i))]
        got = {k: sum(f(i, runs[BASE][i["id"]]) for i in sub_items) for k, f in SCORES.items()}
        print(f"{BASE} {part or 'all'} (n={len(sub_items)}): {got}", dict(Counter(i["verdict"] for i in sub_items)))
    print(f"paired against {BASE} (other wins / base wins / p):")
    for name, run in runs.items():
        if name == BASE:
            continue
        cells = []
        for k, f in SCORES.items():
            pairs = [(f(i, run.get(i["id"], {})), f(i, runs[BASE][i["id"]])) for i in items]
            a, b = sum(x and not y for x, y in pairs), sum(y and not x for x, y in pairs)
            cells.append(f"{k} {a}/{b} p={sign_test(a, b):.3f}")
        print(f"  {name}: " + "; ".join(cells))


if __name__ == "__main__":
    probe() if sys.argv[1:] == ["probe"] else main()
