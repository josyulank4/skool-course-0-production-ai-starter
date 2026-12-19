"""Lab 3: Ship, Hold, or Cut: The Review.

The held-back set is opened for the first time. Both pipelines are measured
against readiness gates stated in advance, and the verdict -- SHIP, HOLD, or
CUT -- is computed from those measurements, whatever it lands on.
"""

import triagecommon as tc
import triagepipe as tp
import triagereview as tr


def main():
    tickets = tc.generate_tickets()
    held = tc.held_back(tickets)
    print("Lab 3: Ship, Hold, or Cut: The Review")
    print(f"Opening the held-back set ({len(held)} tickets) for the first time.")
    print()
    naive = tp.evaluate(tp.naive_predict, held)
    engineered = tp.evaluate(tp.engineered_predict, held)
    for line in tp.headline_lines("naive (as-found) [held-back]", naive):
        print(f"  {line}")
    print()
    for line in tp.headline_lines("engineered (guarded) [held-back]", engineered):
        print(f"  {line}")
    saving = naive["monthly_cost_usd"] - engineered["monthly_cost_usd"]
    print()
    print(f"  monthly model saving at {tp.MONTHLY_VOLUME:,} tickets: "
          f"${saving:,.2f} (${naive['monthly_cost_usd']:,.2f} -> "
          f"${engineered['monthly_cost_usd']:,.2f})")
    print()
    print("Per-category, engineered pipeline [held-back]:")
    for category in tc.CATEGORIES:
        subset = [t for t in held if t["true_category"] == category]
        m = tp.evaluate(tp.engineered_predict, subset)
        n = tp.evaluate(tp.naive_predict, subset)
        print(f"  {category:<10} category accuracy naive {n['category_accuracy']:.0%} "
              f"-> engineered {m['category_accuracy']:.0%}; "
              f"wrong-action {m['wrong_action_rate']:.0%}; "
              f"human-touch {m['human_touch_rate']:.0%} (n={len(subset)})")
    print()
    print("Hard slices, engineered pipeline [held-back]:")
    for flag in ("ambiguous", "noisy"):
        hard = [t for t in held if t[flag]]
        rest = [t for t in held if not t[flag]]
        print(f"  {flag}: category accuracy "
              f"{tp.evaluate(tp.engineered_predict, hard)['category_accuracy']:.1%} "
              f"({len(hard)} tickets) vs "
              f"{tp.evaluate(tp.engineered_predict, rest)['category_accuracy']:.1%} "
              "on the rest")
    print()
    print("FAILURE BEFORE FIX -- the as-found pipeline against the same gates:")
    _verdict, lines = tr.review_lines(naive)
    for line in lines:
        print(f"  {line}")
    print()
    print("The engineered pipeline against the gates:")
    verdict, lines = tr.review_lines(engineered)
    for line in lines:
        print(f"  {line}")
    print()
    if verdict == "SHIP":
        print("Every gate passes on data the tuning never saw. Ship it --")
        print("and keep measuring, because production will move the numbers.")
    elif verdict == "HOLD":
        print("Not yet. A narrow miss on held-back data is the review doing")
        print("its job: fix the missing gate (more golden examples for the")
        print("weak slice, or a tighter confidence gate), re-measure on fresh")
        print("held-back data, and only then ship. Holding is a decision,")
        print("not a failure -- shipping a known miss would be.")
    else:
        print("Cut this shape. An outright gate failure on held-back data")
        print("means the design, not the tuning, is wrong. Redesign, then")
        print("re-enter the review with fresh held-back data.")


if __name__ == "__main__":
    main()
