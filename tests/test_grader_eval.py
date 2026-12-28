from evals import audit
from evals.grader_eval import HERE, corrected_ok, fixes, parse, summary


def test_the_set_parses_and_fixes_score():
    items = parse((HERE / "grader_set.md").read_text(encoding="utf-8"))
    assert len(items) == 66 and sum(i["verdict"] == "correct" for i in items) == 18
    g65 = next(i for i in items if i["id"] == "g65")
    assert fixes(g65["errors"]) == [["끝내지", "마무리하지"], ["못했습니다", "못했어요"]]
    assert corrected_ok(g65, {"corrected": "아파서 보고서를 마무리하지 못했어요."})
    assert not corrected_ok(g65, {"corrected": "아파서 보고서를 끝내지 못했어."})
    g01 = items[0]
    assert corrected_ok(g01, {"corrected": g01["answer"] + "!"}) and not corrected_ok(g01, {"error": "x"})
    s = summary("m", [g01, g65], [{"verdict": "minor", "corrected": "", "seconds": 2.0}, {"error": "x"}])
    assert (s["false_alarms"], s["failures"], s["verdict"]) == (1, 1, 0)


def test_unchecked_items_are_left_out():
    text = "### g1 · x\n- answer: a\n- check:\n\n### g2 · x\n- answer: b\n- check: drop\n\n### g3 · x\n- check: fix y\n"
    assert [i["id"] for i in parse(text)] == ["g3"]


def test_a_spacing_fix_needs_the_space():
    item = {"verdict": "minor", "errors": "늦을것 → 늦을 것: spacing"}
    assert not corrected_ok(item, {"corrected": "오늘 좀 늦을것 같아요."})
    assert corrected_ok(item, {"corrected": "오늘 좀 늦을 것 같아요"})


def test_audit_sign_test_and_floors():
    assert audit.sign_test(0, 0) == 1.0
    assert audit.sign_test(5, 0) == 0.0625
    assert audit.sign_test(6, 6) == 1.0
    items = [{"id": f"g{n}", "group": "x", "task": "translate", "verdict": v, "answer": "가", "errors": "none" if v == "correct" else "가 → 나: x"}
             for n, v in enumerate(["correct", "minor", "minor"], 1)]
    f = audit.floors(items)
    assert f["always correct"] == {"verdict": 1, "flag": 1, "correction": 1}
    assert f["most common per task"]["verdict"] == 2
    assert [audit.split(i) for i in items] == ["tune", "confirm", "tune"]
