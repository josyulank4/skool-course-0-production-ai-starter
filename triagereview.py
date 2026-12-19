"""The readiness review: ship, hold, or cut -- decided by measured gates.

Gates are stated before the numbers are looked at, then the verdict is
computed from the held-back measurements, whatever it lands on. A gate can
pass, miss narrowly (within its tolerance band), or fail outright:

- SHIP: every gate passes.
- HOLD: no outright failure, but at least one narrow miss to fix first.
- CUT:  at least one outright failure -- do not launch this shape.
"""

# (metric key, label, comparator, threshold, narrow-miss tolerance)
GATES = [
    ("category_accuracy", "category accuracy >= 85%", ">=", 0.85, 0.03),
    ("exact_match", "exact match >= 55%", ">=", 0.55, 0.05),
    ("wrong_action_rate", "wrong-action rate <= 5%", "<=", 0.05, 0.02),
    ("human_touch_rate", "human-touch rate <= 40%", "<=", 0.40, 0.05),
    ("mean_latency_ms", "mean latency <= 800 ms", "<=", 800.0, 100.0),
    ("cost_per_ticket_usd", "cost per ticket <= $0.0100", "<=", 0.0100, 0.002),
]


def _format_value(key, value):
    if key == "mean_latency_ms":
        return f"{value:.0f} ms"
    if key == "cost_per_ticket_usd":
        return f"${value:.4f}"
    return f"{value:.1%}"


def review(metrics):
    """Return (verdict, [gate result dicts]) computed from measured metrics."""
    results = []
    for key, label, comparator, threshold, tolerance in GATES:
        value = metrics[key]
        if comparator == ">=":
            status = ("PASS" if value >= threshold
                      else "NARROW MISS" if value >= threshold - tolerance
                      else "FAIL")
        else:
            status = ("PASS" if value <= threshold
                      else "NARROW MISS" if value <= threshold + tolerance
                      else "FAIL")
        results.append({"key": key, "label": label, "value": value,
                        "status": status})
    if any(r["status"] == "FAIL" for r in results):
        verdict = "CUT"
    elif any(r["status"] == "NARROW MISS" for r in results):
        verdict = "HOLD"
    else:
        verdict = "SHIP"
    return verdict, results


def review_lines(metrics):
    verdict, results = review(metrics)
    lines = ["readiness gates (held-back set):"]
    for result in results:
        lines.append(f"  [{result['status']}] {result['label']} "
                     f"-- measured {_format_value(result['key'], result['value'])}")
    lines.append(f"verdict: {verdict}")
    return verdict, lines
