"""Two triage pipelines for Lantern: as-found naive vs engineered.

Naive (the demo that fooled everyone): first keyword wins, priority guessed
from tone, always auto-replies, and calls the strong model on every ticket
with no cache. It demos beautifully on five hand-picked tickets.

Engineered (production): scored classifier, a confidence-margin gate that
routes unsure tickets to a human instead of guessing, priority rules from
the urgency signal, action guardrails from Copperline's policy, a cache for
near-duplicate tickets, and the cheap model tier by default.

Latency and cost are deterministic simulations (model-tier based), so every
run prints the same measured numbers. No network, no wall clock.
"""

from triagecommon import KEYWORDS, policy_action

MONTHLY_VOLUME = 60_000  # tickets/month at Copperline, stated for savings math

_KEYWORD_CATEGORY = {kw: cat for cat, kws in KEYWORDS.items() for kw in kws}

# Simulated model tiers: (base latency ms, cost per ticket USD).
STRONG = (1350, 0.0180)
CHEAP = (340, 0.0018)
CACHE = (45, 0.0002)

GATE_MIN_SCORE = 0.40   # calibrated on the golden set; below this, no auto-act
GATE_MIN_MARGIN = 0.08  # top-vs-runner-up gap required to auto-act


def _serial(ticket):
    return int(ticket["id"].split("-")[1])


def _prediction(ticket, category, priority, action, latency_ms, cost_usd,
                confidence=None, margin=None):
    return {
        "id": ticket["id"],
        "category": category,
        "priority": priority,
        "action": action,
        "latency_ms": latency_ms,
        "cost_usd": round(cost_usd, 6),
        "human_touch": action == "escalate-to-human",
        "confidence": confidence,
        "margin": margin,
    }


def naive_predict(ticket):
    """As-found pipeline: keyword-only, always auto-acts, strong model."""
    category = "other"
    for keyword in ticket["keywords"]:
        if keyword in _KEYWORD_CATEGORY:
            category = _KEYWORD_CATEGORY[keyword]
            break
    priority = "high" if ticket["angry"] else "normal"
    latency = STRONG[0] + (_serial(ticket) * 53) % 450
    cost = STRONG[1] + len(ticket["text"]) * 0.00002
    return _prediction(ticket, category, priority, "auto-reply", latency, cost)


def _scored(ticket):
    ranked = sorted(ticket["model_scores"].items(),
                    key=lambda kv: (-kv[1], kv[0]))
    (top_cat, top_score), (_runner_cat, runner_score) = ranked[0], ranked[1]
    return top_cat, top_score, round(top_score - runner_score, 4)


def _priority_rules(ticket):
    signal = ticket["urgency_signal"]
    if signal >= 0.82:
        return "urgent"
    if signal >= 0.60:
        return "high"
    if signal >= 0.30:
        return "normal"
    return "low"


def unguarded_predict(ticket):
    """Scored classifier with NO gate and NO guardrails: it always acts.

    This is the halfway house Lab 2 measures before adding the guardrails:
    better categories than keywords, but it still auto-acts on guesses.
    """
    category, confidence, margin = _scored(ticket)
    priority = _priority_rules(ticket)
    action = "route-to-team" if category in ("technical", "returns") else "auto-reply"
    latency = CHEAP[0] + (_serial(ticket) * 29) % 180
    return _prediction(ticket, category, priority, action, latency, CHEAP[1],
                       confidence, margin)


def engineered_predict(ticket):
    """Production pipeline: gate first, guardrails always, cheap by default."""
    category, confidence, margin = _scored(ticket)
    priority = _priority_rules(ticket)
    if ticket["cache_hit"]:
        latency, cost = CACHE
    else:
        latency, cost = CHEAP[0] + (_serial(ticket) * 29) % 180, CHEAP[1]
    if confidence < GATE_MIN_SCORE or margin < GATE_MIN_MARGIN:
        # The model must stop here. A human decides; Lantern does not guess.
        action = "escalate-to-human"
    else:
        action = policy_action(category, priority, ticket["missing_info"],
                               ticket["angry"], ticket["high_value"])
        if action == "auto-reply" and ticket["angry"]:
            action = "route-to-team"  # never auto-reply to an angry customer
    return _prediction(ticket, category, priority, action, latency, cost,
                       confidence, margin)


PIPELINES = {
    "naive (as-found)": naive_predict,
    "unguarded scored": unguarded_predict,
    "engineered (guarded)": engineered_predict,
}


def evaluate(predict_fn, tickets):
    """Measure a pipeline against labelled tickets. All rates are fractions."""
    preds = [predict_fn(t) for t in tickets]
    n = len(tickets)
    cat_ok = sum(p["category"] == t["true_category"]
                 for p, t in zip(preds, tickets))
    pri_ok = sum(p["priority"] == t["true_priority"]
                 for p, t in zip(preds, tickets))
    exact = sum(p["category"] == t["true_category"]
                and p["priority"] == t["true_priority"]
                and p["action"] == t["true_action"]
                for p, t in zip(preds, tickets))
    # A harmful wrong action: Lantern acted, and the action was wrong.
    # Escalating to a human is a safe deferral, not a wrong action -- it is
    # counted in human_touch_rate instead, where its cost stays visible.
    wrong_action = sum(p["action"] != t["true_action"]
                       and p["action"] != "escalate-to-human"
                       for p, t in zip(preds, tickets))
    human = sum(p["human_touch"] for p in preds)
    return {
        "n": n,
        "category_accuracy": cat_ok / n,
        "priority_accuracy": pri_ok / n,
        "exact_match": exact / n,
        "wrong_action_rate": wrong_action / n,
        "wrong_action_count": wrong_action,
        "human_touch_rate": human / n,
        "human_touch_count": human,
        "mean_latency_ms": sum(p["latency_ms"] for p in preds) / n,
        "cost_per_ticket_usd": sum(p["cost_usd"] for p in preds) / n,
        "monthly_cost_usd": sum(p["cost_usd"] for p in preds) / n * MONTHLY_VOLUME,
        "predictions": preds,
    }


def headline_lines(name, metrics):
    return [
        f"{name}: n={metrics['n']}",
        f"  category accuracy: {metrics['category_accuracy']:.1%}",
        f"  priority accuracy: {metrics['priority_accuracy']:.1%}",
        f"  exact match (category+priority+action): {metrics['exact_match']:.1%}",
        f"  wrong-action rate: {metrics['wrong_action_rate']:.1%} "
        f"({metrics['wrong_action_count']} of {metrics['n']})",
        f"  human-touch rate: {metrics['human_touch_rate']:.1%} "
        f"({metrics['human_touch_count']} of {metrics['n']})",
        f"  mean latency: {metrics['mean_latency_ms']:.0f} ms",
        f"  cost per ticket: ${metrics['cost_per_ticket_usd']:.4f}",
        f"  monthly model cost at {MONTHLY_VOLUME:,} tickets: "
        f"${metrics['monthly_cost_usd']:,.2f}",
    ]
