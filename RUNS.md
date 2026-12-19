# RUNS.md — verbatim program output

Verbatim stdout of every lab program and of `validate.py`, captured by
executing the code in this repo. This file is the figure source of record
for the course narration: every number spoken in a lesson comes from here.
The validate.py run recorded at the end ends with its checks passed count.

## lab1_tour.py

```text
Lab 1: Tour the Triage Estate
Lantern triages Copperline Logistics support tickets:
  category (billing/delivery/account/technical/returns/other),
  priority (low/normal/high/urgent),
  action (auto-reply/route-to-team/escalate-to-human/request-info).

The frozen dataset:
  tickets: 240 (golden 120, held-back 120)
  per category: account=40, billing=40, delivery=40, other=40, returns=40, technical=40
  true priority: high=56, low=62, normal=108, urgent=14
  true action: auto-reply=88, escalate-to-human=47, request-info=21, route-to-team=84
  ambiguous: 63, noisy: 45, missing-info: 29, cache-hit candidates: 57
  fixture SHA-256: 37c5bd68c115880410ce64985d826195c222c65def33dde2df3ec122d8e79e0e

Three held-back tickets, as Lantern sees them:
  T-001: Can you send a copy of the bill for our records?
      truth: billing / normal / auto-reply
  T-006: After the press issue last week, now can you send a copy of the payment for our records?
      truth: billing / normal / escalate-to-human
  T-007: Our finance team is querying the payment on this order.
      truth: billing / high / route-to-team

The as-found pipeline: first keyword wins, priority from tone,
always auto-replies, strong model on every ticket, no cache.
Measured on the held-back set (never used for tuning):
  naive (as-found) [held-back]: n=120
    category accuracy: 67.5%
    priority accuracy: 41.7%
    exact match (category+priority+action): 12.5%
    wrong-action rate: 60.8% (73 of 120)
    human-touch rate: 0.0% (0 of 120)
    mean latency: 1583 ms
    cost per ticket: $0.0193
    monthly model cost at 60,000 tickets: $1,160.00

FAILURE BEFORE FIX -- wrong actions the demo never showed:
  T-006: After the press issue last week, now can you send a copy of the payment for our records?
      naive said: other / normal / auto-reply
      truth was:  billing / normal / escalate-to-human
  T-007: Our finance team is querying the payment on this order.
      naive said: billing / normal / auto-reply
      truth was:  billing / high / route-to-team
  T-010: Can you send a copy of the invoice for our records?
      naive said: billing / normal / auto-reply
      truth was:  billing / low / escalate-to-human
  T-018: Can you send a copy of the charge for our records?
      naive said: billing / normal / auto-reply
      truth was:  billing / urgent / escalate-to-human
  T-019: After the press issue last week, now I have a question about the invoice on this month's statement.
      naive said: other / normal / auto-reply
      truth was:  billing / high / route-to-team

  naive category accuracy on ambiguous tickets: 23.5% (34 tickets) vs 84.9% on the rest
  naive category accuracy on noisy tickets: 8.7% (23 tickets) vs 81.4% on the rest

Lesson: the demo tickets were clean. Production tickets are
ambiguous, typo'd, and often need a human -- and a pipeline that
always auto-acts turns every one of those into a wrong action.
```

## lab2_pipeline.py

```text
Lab 2: Build the Guarded Triage Pipeline
Calibrating on the golden set (120 tickets); held-back set stays sealed for Lab 3.

Step 1 -- scored classifier, NO gate, NO guardrails (always acts):
  unguarded scored [golden]: n=120
    category accuracy: 90.8%
    priority accuracy: 93.3%
    exact match (category+priority+action): 45.0%
    wrong-action rate: 46.7% (56 of 120)
    human-touch rate: 0.0% (0 of 120)
    mean latency: 428 ms
    cost per ticket: $0.0018
    monthly model cost at 60,000 tickets: $108.00
  check [FAIL]: unguarded wrong-action rate 46.7% vs limit 5%
  Better categories than keywords -- and it still auto-acts on
  guesses, urgent tickets, and angry customers. That is the failure.

Step 2 -- add the guardrails:
  confidence gate: top score >= 0.4 and margin >= 0.08, else escalate to a human
  priority rules from the urgency signal; action guardrails from
  Copperline policy (urgent/high-value/angry never auto-replied,
  missing info requests info); cache for near-duplicates;
  cheap model tier by default instead of strong on everything.
  engineered (guarded) [golden]: n=120
    category accuracy: 90.8%
    priority accuracy: 93.3%
    exact match (category+priority+action): 75.8%
    wrong-action rate: 3.3% (4 of 120)
    human-touch rate: 35.0% (42 of 120)
    mean latency: 332 ms
    cost per ticket: $0.0014
    monthly model cost at 60,000 tickets: $84.00
  check [PASS]: guarded wrong-action rate 3.3% vs limit 5%

  human touches: 42 of 120 golden tickets (35.0%) -- safety has a visible cost
  cache hits: 30 of 120 golden tickets served at 45 ms / $0.0002 instead of a model call

Tickets the gate stopped Lantern from guessing on (examples):
  T-059: Separate from my payment question: the parcel shows delivered but nothing arrived at our dock.
      confidence 0.34, margin 0.04 -> human decides (truth: delivery / auto-reply)
  T-069: This is not about the refund, but I am chasing the delivery for order due yesterday, where is it? I do not have the order number handy.
      confidence 0.29, margin 0.03 -> human decides (truth: delivery / route-to-team)
  T-072: This is not about the careers, but I am chasing the courier for order due yesterday, where is it?
      confidence 0.40, margin 0.11 -> human decides (truth: delivery / auto-reply)

Lesson: accuracy is not safety. The gate converts would-be wrong
actions into human touches -- a cost you can see, staff, and tune,
instead of errors your customers discover for you.
```

## lab3_review.py

```text
Lab 3: Ship, Hold, or Cut: The Review
Opening the held-back set (120 tickets) for the first time.

  naive (as-found) [held-back]: n=120
    category accuracy: 67.5%
    priority accuracy: 41.7%
    exact match (category+priority+action): 12.5%
    wrong-action rate: 60.8% (73 of 120)
    human-touch rate: 0.0% (0 of 120)
    mean latency: 1583 ms
    cost per ticket: $0.0193
    monthly model cost at 60,000 tickets: $1,160.00

  engineered (guarded) [held-back]: n=120
    category accuracy: 94.2%
    priority accuracy: 93.3%
    exact match (category+priority+action): 73.3%
    wrong-action rate: 5.8% (7 of 120)
    human-touch rate: 31.7% (38 of 120)
    mean latency: 346 ms
    cost per ticket: $0.0014
    monthly model cost at 60,000 tickets: $86.40

  monthly model saving at 60,000 tickets: $1,073.60 ($1,160.00 -> $86.40)

Per-category, engineered pipeline [held-back]:
  billing    category accuracy naive 65% -> engineered 85%; wrong-action 0%; human-touch 45% (n=20)
  delivery   category accuracy naive 65% -> engineered 95%; wrong-action 15%; human-touch 20% (n=20)
  account    category accuracy naive 60% -> engineered 100%; wrong-action 5%; human-touch 25% (n=20)
  technical  category accuracy naive 70% -> engineered 90%; wrong-action 10%; human-touch 20% (n=20)
  returns    category accuracy naive 65% -> engineered 95%; wrong-action 0%; human-touch 60% (n=20)
  other      category accuracy naive 80% -> engineered 100%; wrong-action 5%; human-touch 20% (n=20)

Hard slices, engineered pipeline [held-back]:
  ambiguous: category accuracy 79.4% (34 tickets) vs 100.0% on the rest
  noisy: category accuracy 82.6% (23 tickets) vs 96.9% on the rest

FAILURE BEFORE FIX -- the as-found pipeline against the same gates:
  readiness gates (held-back set):
    [FAIL] category accuracy >= 85% -- measured 67.5%
    [FAIL] exact match >= 55% -- measured 12.5%
    [FAIL] wrong-action rate <= 5% -- measured 60.8%
    [PASS] human-touch rate <= 40% -- measured 0.0%
    [FAIL] mean latency <= 800 ms -- measured 1583 ms
    [FAIL] cost per ticket <= $0.0100 -- measured $0.0193
  verdict: CUT

The engineered pipeline against the gates:
  readiness gates (held-back set):
    [PASS] category accuracy >= 85% -- measured 94.2%
    [PASS] exact match >= 55% -- measured 73.3%
    [NARROW MISS] wrong-action rate <= 5% -- measured 5.8%
    [PASS] human-touch rate <= 40% -- measured 31.7%
    [PASS] mean latency <= 800 ms -- measured 346 ms
    [PASS] cost per ticket <= $0.0100 -- measured $0.0014
  verdict: HOLD

Not yet. A narrow miss on held-back data is the review doing
its job: fix the missing gate (more golden examples for the
weak slice, or a tighter confidence gate), re-measure on fresh
held-back data, and only then ship. Holding is a decision,
not a failure -- shipping a known miss would be.
```

## validate.py

```text
[PASS] all 13 titles <= 50 chars -- longest 40 chars
[PASS] course shape is 3 modules x 3 lessons = 9
[PASS] fixture SHA-256 matches recorded value -- 37c5bd68c115880410ce64985d826195c222c65def33dde2df3ec122d8e79e0e
[PASS] README records the fixture SHA-256
[PASS] dataset has 240 tickets -- n=240
[PASS] 40 tickets per category (6 categories) -- billing=40, delivery=40, account=40, technical=40, returns=40, other=40
[PASS] golden split has 120 tickets
[PASS] held-back split has 120 tickets
[PASS] splits are stratified 20 golden / 20 held-back per category
[PASS] ticket ids are unique
[PASS] model scores sum to 1.0 on every ticket
[PASS] all true labels are in the declared vocabularies
[PASS] fixture generation is deterministic
[PASS] naive held-back headline matches recorded figures exactly
[PASS] engineered held-back headline matches recorded figures exactly
[PASS] unguarded golden run fails the 5% wrong-action check (46.7%)
[PASS] guarded golden run passes the 5% wrong-action check (3.3%)
[PASS] monthly saving at 60,000 tickets is exactly $1,073.60 -- $1,073.60
[PASS] engineered held-back verdict is HOLD -- HOLD
[PASS] naive held-back verdict is CUT -- CUT
[PASS] gate statuses are PASS/PASS/NARROW MISS/PASS/PASS/PASS -- PASS, PASS, NARROW MISS, PASS, PASS, PASS
[PASS] README category-accuracy row matches measurements
[PASS] README exact-match row matches measurements
[PASS] README wrong-action row matches measurements
[PASS] README human-touch row matches measurements
[PASS] README latency and cost rows match measurements
[PASS] README states the $1,073.60 saving and the HOLD verdict
[PASS] lab1_tour.py runs clean (exit 0) and its verbatim stdout is recorded in RUNS.md
[PASS] lab2_pipeline.py runs clean (exit 0) and its verbatim stdout is recorded in RUNS.md
[PASS] lab3_review.py runs clean (exit 0) and its verbatim stdout is recorded in RUNS.md
[PASS] RUNS.md records a validate.py run
31/31 checks passed
```
