"""Validate the Production AI Starter lab repo, standalone.

Recomputes the fixture and every headline measurement from code and checks
them, with exact equality, against the figures claimed in README.md and
RUNS.md. Also runs each lab program and confirms its verbatim stdout is
recorded in RUNS.md. Exit 0 only if every check passes.

This repo is cloned on its own by students, so the course titles are kept
here as a local copy rather than imported from outside the repo.
"""

import subprocess
import sys
from collections import Counter
from pathlib import Path

import triagecommon as tc
import triagepipe as tp
import triagereview as tr

ROOT = Path(__file__).resolve().parent

COURSE_TITLE = "Production AI Starter"
MODULES = [
    ("Start Here: Production Is Different", [
        "Welcome: The Demo That Fooled Everyone",
        "What Production AI Actually Demands",
        "Meet Lantern: A Support Triage Assistant",
    ]),
    ("The Production Mindset", [
        "Measure First: Accuracy Is a Number",
        "Guardrails: When the Model Must Stop",
        "Cost and Latency: The Quiet Killers",
    ]),
    ("Hands-On Labs: Build It Yourself", [
        "Lab 1: Tour the Triage Estate",
        "Lab 2: Build the Guarded Triage Pipeline",
        "Lab 3: Ship, Hold, or Cut: The Review",
    ]),
]
LAB_PROGRAMS = ["lab1_tour.py", "lab2_pipeline.py", "lab3_review.py"]

EXPECTED_HEADLINES = {
    "naive_held": [
        "naive (as-found) [held-back]: n=120",
        "  category accuracy: 67.5%",
        "  priority accuracy: 41.7%",
        "  exact match (category+priority+action): 12.5%",
        "  wrong-action rate: 60.8% (73 of 120)",
        "  human-touch rate: 0.0% (0 of 120)",
        "  mean latency: 1583 ms",
        "  cost per ticket: $0.0193",
        "  monthly model cost at 60,000 tickets: $1,160.00",
    ],
    "engineered_held": [
        "engineered (guarded) [held-back]: n=120",
        "  category accuracy: 94.2%",
        "  priority accuracy: 93.3%",
        "  exact match (category+priority+action): 73.3%",
        "  wrong-action rate: 5.8% (7 of 120)",
        "  human-touch rate: 31.7% (38 of 120)",
        "  mean latency: 346 ms",
        "  cost per ticket: $0.0014",
        "  monthly model cost at 60,000 tickets: $86.40",
    ],
    "unguarded_golden": [
        "unguarded scored [golden]: n=120",
        "  category accuracy: 90.8%",
        "  priority accuracy: 93.3%",
        "  exact match (category+priority+action): 45.0%",
        "  wrong-action rate: 46.7% (56 of 120)",
        "  human-touch rate: 0.0% (0 of 120)",
        "  mean latency: 428 ms",
        "  cost per ticket: $0.0018",
        "  monthly model cost at 60,000 tickets: $108.00",
    ],
    "engineered_golden": [
        "engineered (guarded) [golden]: n=120",
        "  category accuracy: 90.8%",
        "  priority accuracy: 93.3%",
        "  exact match (category+priority+action): 75.8%",
        "  wrong-action rate: 3.3% (4 of 120)",
        "  human-touch rate: 35.0% (42 of 120)",
        "  mean latency: 332 ms",
        "  cost per ticket: $0.0014",
        "  monthly model cost at 60,000 tickets: $84.00",
    ],
}

RESULTS = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    RESULTS.append(condition)
    suffix = f" -- {detail}" if detail else ""
    print(f"[{status}] {name}{suffix}")


def main():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    runs = (ROOT / "RUNS.md").read_text(encoding="utf-8")
    tickets = tc.generate_tickets()
    golden, held = tc.golden(tickets), tc.held_back(tickets)

    titles = [COURSE_TITLE]
    for module, lessons in MODULES:
        titles.append(module)
        titles.extend(lessons)
    check("all 13 titles <= 50 chars",
          len(titles) == 13 and all(len(t) <= 50 for t in titles),
          f"longest {max(len(t) for t in titles)} chars")
    check("course shape is 3 modules x 3 lessons = 9",
          len(MODULES) == 3 and all(len(m[1]) == 3 for m in MODULES))
    check("fixture SHA-256 matches recorded value",
          tc.fixture_hash(tickets) == tc.FIXTURE_SHA256, tc.FIXTURE_SHA256)
    check("README records the fixture SHA-256", tc.FIXTURE_SHA256 in readme)
    check("dataset has 240 tickets", len(tickets) == 240, f"n={len(tickets)}")
    per_category = Counter(t["true_category"] for t in tickets)
    check("40 tickets per category (6 categories)",
          per_category == Counter({c: 40 for c in tc.CATEGORIES}),
          ", ".join(f"{c}={per_category[c]}" for c in tc.CATEGORIES))
    check("golden split has 120 tickets", len(golden) == 120)
    check("held-back split has 120 tickets", len(held) == 120)
    stratified = all(
        sum(1 for t in golden if t["true_category"] == c) == 20
        and sum(1 for t in held if t["true_category"] == c) == 20
        for c in tc.CATEGORIES)
    check("splits are stratified 20 golden / 20 held-back per category",
          stratified)
    check("ticket ids are unique",
          len({t["id"] for t in tickets}) == len(tickets))
    check("model scores sum to 1.0 on every ticket",
          all(abs(sum(t["model_scores"].values()) - 1.0) < 0.001
              for t in tickets))
    check("all true labels are in the declared vocabularies",
          all(t["true_category"] in tc.CATEGORIES
              and t["true_priority"] in tc.PRIORITIES
              and t["true_action"] in tc.ACTIONS for t in tickets))
    check("fixture generation is deterministic",
          tc.fixture_hash(tc.generate_tickets()) == tc.FIXTURE_SHA256)

    naive_held = tp.evaluate(tp.naive_predict, held)
    engineered_held = tp.evaluate(tp.engineered_predict, held)
    unguarded_golden = tp.evaluate(tp.unguarded_predict, golden)
    engineered_golden = tp.evaluate(tp.engineered_predict, golden)
    check("naive held-back headline matches recorded figures exactly",
          tp.headline_lines("naive (as-found) [held-back]", naive_held)
          == EXPECTED_HEADLINES["naive_held"])
    check("engineered held-back headline matches recorded figures exactly",
          tp.headline_lines("engineered (guarded) [held-back]", engineered_held)
          == EXPECTED_HEADLINES["engineered_held"])
    check("unguarded golden run fails the 5% wrong-action check (46.7%)",
          tp.headline_lines("unguarded scored [golden]", unguarded_golden)
          == EXPECTED_HEADLINES["unguarded_golden"]
          and unguarded_golden["wrong_action_rate"] > 0.05)
    check("guarded golden run passes the 5% wrong-action check (3.3%)",
          tp.headline_lines("engineered (guarded) [golden]", engineered_golden)
          == EXPECTED_HEADLINES["engineered_golden"]
          and engineered_golden["wrong_action_rate"] <= 0.05)
    saving = naive_held["monthly_cost_usd"] - engineered_held["monthly_cost_usd"]
    check("monthly saving at 60,000 tickets is exactly $1,073.60",
          f"${saving:,.2f}" == "$1,073.60", f"${saving:,.2f}")
    verdict, gate_results = tr.review(engineered_held)
    naive_verdict, _ = tr.review(naive_held)
    check("engineered held-back verdict is HOLD", verdict == "HOLD", verdict)
    check("naive held-back verdict is CUT", naive_verdict == "CUT", naive_verdict)
    check("gate statuses are PASS/PASS/NARROW MISS/PASS/PASS/PASS",
          [r["status"] for r in gate_results]
          == ["PASS", "PASS", "NARROW MISS", "PASS", "PASS", "PASS"],
          ", ".join(r["status"] for r in gate_results))

    check("README category-accuracy row matches measurements",
          "| Category accuracy | 67.5% | 94.2% |" in readme)
    check("README exact-match row matches measurements",
          "| Exact match (category+priority+action) | 12.5% | 73.3% |" in readme)
    check("README wrong-action row matches measurements",
          "| Wrong-action rate | 60.8% (73 of 120) | 5.8% (7 of 120) |" in readme)
    check("README human-touch row matches measurements",
          "| Human-touch rate | 0.0% (0 of 120) | 31.7% (38 of 120) |" in readme)
    check("README latency and cost rows match measurements",
          "| Mean latency | 1583 ms | 346 ms |" in readme
          and "| Cost per ticket | $0.0193 | $0.0014 |" in readme
          and "| Monthly model cost at 60,000 tickets | $1,160.00 | $86.40 |"
          in readme)
    check("README states the $1,073.60 saving and the HOLD verdict",
          "$1,073.60" in readme and "HOLD" in readme)

    for program in LAB_PROGRAMS:
        proc = subprocess.run([sys.executable, program], cwd=ROOT,
                              capture_output=True, text=True)
        check(f"{program} runs clean (exit 0) and its verbatim stdout "
              "is recorded in RUNS.md",
              proc.returncode == 0 and proc.stdout.strip() in runs)
    check("RUNS.md records a validate.py run",
          "## validate.py" in runs and "checks passed" in runs)

    passed = sum(RESULTS)
    print(f"{passed}/{len(RESULTS)} checks passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
