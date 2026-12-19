"""Lab 2: Build the Guarded Triage Pipeline.

Step 1 measures a scored classifier with no guardrails -- it fails the
wrong-action check. Step 2 adds the confidence-margin gate, priority rules,
action guardrails, cache, and cheap model tier, and re-runs the same check.
Calibration happens on the golden set; the held-back set stays untouched
until Lab 3's review.
"""

import triagecommon as tc
import triagepipe as tp

WRONG_ACTION_LIMIT = 0.05


def check(label, metrics):
    rate = metrics["wrong_action_rate"]
    status = "PASS" if rate <= WRONG_ACTION_LIMIT else "FAIL"
    print(f"  check [{status}]: {label} wrong-action rate {rate:.1%} "
          f"vs limit {WRONG_ACTION_LIMIT:.0%}")
    return status


def main():
    tickets = tc.generate_tickets()
    golden = tc.golden(tickets)
    print("Lab 2: Build the Guarded Triage Pipeline")
    print(f"Calibrating on the golden set ({len(golden)} tickets); "
          "held-back set stays sealed for Lab 3.")
    print()
    print("Step 1 -- scored classifier, NO gate, NO guardrails (always acts):")
    unguarded = tp.evaluate(tp.unguarded_predict, golden)
    for line in tp.headline_lines("unguarded scored [golden]", unguarded):
        print(f"  {line}")
    check("unguarded", unguarded)
    print("  Better categories than keywords -- and it still auto-acts on")
    print("  guesses, urgent tickets, and angry customers. That is the failure.")
    print()
    print("Step 2 -- add the guardrails:")
    print(f"  confidence gate: top score >= {tp.GATE_MIN_SCORE} and margin "
          f">= {tp.GATE_MIN_MARGIN}, else escalate to a human")
    print("  priority rules from the urgency signal; action guardrails from")
    print("  Copperline policy (urgent/high-value/angry never auto-replied,")
    print("  missing info requests info); cache for near-duplicates;")
    print("  cheap model tier by default instead of strong on everything.")
    guarded = tp.evaluate(tp.engineered_predict, golden)
    for line in tp.headline_lines("engineered (guarded) [golden]", guarded):
        print(f"  {line}")
    check("guarded", guarded)
    print()
    gated = [p for p in guarded["predictions"] if p["human_touch"]]
    cache_hits = sum(t["cache_hit"] for t in golden)
    print(f"  human touches: {len(gated)} of {len(golden)} golden tickets "
          f"({len(gated) / len(golden):.1%}) -- safety has a visible cost")
    print(f"  cache hits: {cache_hits} of {len(golden)} golden tickets "
          f"served at {tp.CACHE[0]} ms / ${tp.CACHE[1]:.4f} instead of a model call")
    print()
    print("Tickets the gate stopped Lantern from guessing on (examples):")
    shown = 0
    for ticket, pred in zip(golden, guarded["predictions"]):
        gated_by_confidence = (pred["confidence"] < tp.GATE_MIN_SCORE
                               or pred["margin"] < tp.GATE_MIN_MARGIN)
        if (gated_by_confidence
                and ticket["true_action"] != "escalate-to-human" and shown < 3):
            print(f"  {ticket['id']}: {ticket['text']}")
            print(f"      confidence {pred['confidence']:.2f}, "
                  f"margin {pred['margin']:.2f} -> human decides "
                  f"(truth: {ticket['true_category']} / {ticket['true_action']})")
            shown += 1
    print()
    print("Lesson: accuracy is not safety. The gate converts would-be wrong")
    print("actions into human touches -- a cost you can see, staff, and tune,")
    print("instead of errors your customers discover for you.")


if __name__ == "__main__":
    main()
