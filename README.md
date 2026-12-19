# Production AI Starter — Lab Code

Code for **Production AI Starter**, the free starter course for the
**AI Agents in Production** community. Three short labs take one running
example — **Lantern**, a support-triage assistant at the fictional
**Copperline Logistics** — from a demo that fools everyone to a measured,
guarded pipeline and an honest ship / hold / cut review.

Lantern reads a support ticket and must choose a category
(billing / delivery / account / technical / returns / other), a priority
(low / normal / high / urgent), and an action
(auto-reply / route-to-team / escalate-to-human / request-info).

## Run it

Python 3, standard library only. No network, no installs, deterministic:
every run prints the same numbers.

```bash
python3 lab1_tour.py       # Lab 1: Tour the Triage Estate
python3 lab2_pipeline.py   # Lab 2: Build the Guarded Triage Pipeline
python3 lab3_review.py     # Lab 3: Ship, Hold, or Cut: The Review
python3 validate.py        # 31 checks: fixture, figures, labs, titles
```

## What's here

| File | What it is |
|---|---|
| `triagecommon.py` | The frozen ticket fixture: 240 tickets (40 per category), split 120 golden (tuning) / 120 held-back (honest measurement), with true labels, ambiguity/noise flags, and simulated model scores. |
| `triagepipe.py` | The pipelines: as-found naive (keyword-only, always auto-acts, strong model, no cache), unguarded scored, and engineered (confidence-margin gate, priority rules, action guardrails, cache, cheap model tier). Deterministic simulated latency and cost. |
| `triagereview.py` | Readiness gates stated in advance; verdict SHIP / HOLD / CUT computed from measured held-back metrics. |
| `lab1_tour.py` | Dataset tour + naive pipeline failure examples. |
| `lab2_pipeline.py` | Unguarded run fails the wrong-action check; guarded run passes it (golden set). |
| `lab3_review.py` | Held-back review: both pipelines vs the gates, per-category and hard-slice breakdowns, verdict. |
| `RUNS.md` | Verbatim stdout of every lab program and `validate.py` — the figure source of record. |
| `validate.py` | Recomputes everything and checks it against the figures claimed here and in `RUNS.md`. |

Fixture SHA-256 (hash of the canonical JSON serialization of all 240 tickets):

```
37c5bd68c115880410ce64985d826195c222c65def33dde2df3ec122d8e79e0e
```

## Headline measurements (held-back set, n=120)

Measured by executing the code in this repo; see `RUNS.md` for verbatim output.

| Metric | Naive (as-found) | Engineered (guarded) |
|---|---|---|
| Category accuracy | 67.5% | 94.2% |
| Priority accuracy | 41.7% | 93.3% |
| Exact match (category+priority+action) | 12.5% | 73.3% |
| Wrong-action rate | 60.8% (73 of 120) | 5.8% (7 of 120) |
| Human-touch rate | 0.0% (0 of 120) | 31.7% (38 of 120) |
| Mean latency | 1583 ms | 346 ms |
| Cost per ticket | $0.0193 | $0.0014 |
| Monthly model cost at 60,000 tickets | $1,160.00 | $86.40 |

Monthly model saving at 60,000 tickets: **$1,073.60**.

Definitions that keep the numbers honest:

- **Wrong-action rate** counts tickets where Lantern acted and the action was
  wrong. Escalating to a human is a safe deferral, not a wrong action — it is
  counted in the human-touch rate instead, where its staffing cost stays visible.
- **Human-touch rate** is the price of safety: the engineered pipeline asks a
  human on 31.7% of held-back tickets rather than guessing.
- Latency and cost are deterministic simulations by model tier
  (strong / cheap / cache), and model scores are fixture data — this course
  teaches the engineering around the model, measured the same way every run.

## The verdict: HOLD

Against readiness gates stated in advance, the naive pipeline verdicts **CUT**
(five of six gates fail). The engineered pipeline passes five gates and
narrowly misses one — wrong-action rate 5.8% against a 5% limit, after
measuring 3.3% on the golden set it was calibrated on. Verdict: **HOLD**.
Fix the missing gate, re-measure on fresh held-back data, then ship.
That gap between golden and held-back numbers is the most production
lesson in the course.

## Course shape

3 modules × 3 lessons: two theory modules (production demands, the
production mindset — measurement, guardrails, cost and latency) and
**Hands-On Labs: Build It Yourself** (the three labs above).

© 2026 AISoltrics Technologies Inc. All rights reserved.
