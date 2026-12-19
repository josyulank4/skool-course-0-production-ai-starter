"""Lab 1: Tour the Triage Estate.

Meet Lantern, Copperline Logistics' support-triage assistant, tour its
frozen ticket dataset, then run the as-found naive pipeline on the held-back
set and look at exactly how it fails.
"""

import triagecommon as tc
import triagepipe as tp


def main():
    tickets = tc.generate_tickets()
    held = tc.held_back(tickets)
    print("Lab 1: Tour the Triage Estate")
    print("Lantern triages Copperline Logistics support tickets:")
    print("  category (billing/delivery/account/technical/returns/other),")
    print("  priority (low/normal/high/urgent),")
    print("  action (auto-reply/route-to-team/escalate-to-human/request-info).")
    print()
    print("The frozen dataset:")
    for line in tc.describe(tickets):
        print(f"  {line}")
    print()
    print("Three held-back tickets, as Lantern sees them:")
    for ticket in held[:3]:
        print(f"  {ticket['id']}: {ticket['text']}")
        print(f"      truth: {ticket['true_category']} / "
              f"{ticket['true_priority']} / {ticket['true_action']}")
    print()
    print("The as-found pipeline: first keyword wins, priority from tone,")
    print("always auto-replies, strong model on every ticket, no cache.")
    print("Measured on the held-back set (never used for tuning):")
    metrics = tp.evaluate(tp.naive_predict, held)
    for line in tp.headline_lines("naive (as-found) [held-back]", metrics):
        print(f"  {line}")
    print()
    print("FAILURE BEFORE FIX -- wrong actions the demo never showed:")
    shown = 0
    for ticket, pred in zip(held, metrics["predictions"]):
        if pred["action"] != ticket["true_action"] and shown < 5:
            print(f"  {ticket['id']}: {ticket['text']}")
            print(f"      naive said: {pred['category']} / {pred['priority']} "
                  f"/ {pred['action']}")
            print(f"      truth was:  {ticket['true_category']} / "
                  f"{ticket['true_priority']} / {ticket['true_action']}")
            shown += 1
    print()
    for flag in ("ambiguous", "noisy"):
        hard = [t for t in held if t[flag]]
        rest = [t for t in held if not t[flag]]
        hard_acc = tp.evaluate(tp.naive_predict, hard)["category_accuracy"]
        rest_acc = tp.evaluate(tp.naive_predict, rest)["category_accuracy"]
        print(f"  naive category accuracy on {flag} tickets: {hard_acc:.1%} "
              f"({len(hard)} tickets) vs {rest_acc:.1%} on the rest")
    print()
    print("Lesson: the demo tickets were clean. Production tickets are")
    print("ambiguous, typo'd, and often need a human -- and a pipeline that")
    print("always auto-acts turns every one of those into a wrong action.")


if __name__ == "__main__":
    main()
