"""Shared fixture for the Production AI Starter labs.

Lantern is a support-triage assistant at the fictional Copperline Logistics.
It reads a support ticket and must choose a category, a priority, and an
action. This module generates the frozen ticket dataset every lab measures
against: 240 tickets, 40 per category, split into a 120-ticket golden set
(for tuning) and a 120-ticket held-back set (for honest measurement).

Everything here is deterministic and standard-library only: a seeded RNG, no
network, no wall clock. Model scores are simulated fixture data, not calls
to a real model -- the point of the course is the engineering around the
model, measured the same way every run.
"""

import hashlib
import json
import random
from collections import Counter

SEED = 20261219
CATEGORIES = ["billing", "delivery", "account", "technical", "returns", "other"]
PRIORITIES = ["low", "normal", "high", "urgent"]
ACTIONS = ["auto-reply", "route-to-team", "escalate-to-human", "request-info"]
TICKETS_PER_CATEGORY = 40

# Keywords a simple classifier might look for, per category.
KEYWORDS = {
    "billing": ["invoice", "refund", "charge", "payment", "bill", "subscription"],
    "delivery": ["parcel", "tracking", "courier", "shipment", "delivery", "depot"],
    "account": ["login", "password", "account", "profile", "username", "sign-in"],
    "technical": ["error", "crash", "api", "integration", "timeout", "bug"],
    "returns": ["return", "exchange", "damage", "warranty", "replacement", "label"],
    "other": ["feedback", "partnership", "hours", "compliment", "press", "careers"],
}

# Ticket text templates. {kw} is filled with a true-category keyword;
# ambiguous tickets additionally lead with a decoy keyword from another
# category, which is exactly how real tickets mislead a keyword matcher.
TEMPLATES = {
    "billing": [
        "I have a question about the {kw} on this month's statement.",
        "Can you send a copy of the {kw} for our records?",
        "The {kw} amount does not match the quote we agreed.",
        "Our finance team is querying the {kw} on this order.",
    ],
    "delivery": [
        "I am chasing the {kw} for order due yesterday, where is it?",
        "The {kw} shows delivered but nothing arrived at our dock.",
        "Can the {kw} be redirected to our other warehouse?",
        "This {kw} is late and our customer is waiting.",
    ],
    "account": [
        "I have a problem with the {kw} since this morning.",
        "Please update the {kw} details for our team.",
        "A new starter needs the {kw} set up before Monday.",
        "The {kw} page will not save my changes.",
    ],
    "technical": [
        "We keep hitting the {kw} when we push orders through.",
        "Your {kw} stopped responding during our peak hour.",
        "The {kw} drops roughly one request in twenty.",
        "Since the update the portal shows the {kw} on export.",
    ],
    "returns": [
        "I need help with the {kw} for this faulty item.",
        "How do I arrange the {kw} for a damaged unit?",
        "The {kw} process rejected my reference number.",
        "We received the wrong model, so I am asking about the {kw}.",
    ],
    "other": [
        "Just some {kw} about your driver, he was excellent.",
        "Who do I talk to about the {kw} with your company?",
        "What are your support {kw} over the holiday?",
        "Sending a {kw} for the team who helped us last week.",
    ],
}

DECOY_LEADS = [
    "This is not about the {decoy}, but ",
    "After the {decoy} issue last week, now ",
    "Separate from my {decoy} question: ",
]


def _priority_from_signal(signal):
    if signal >= 0.82:
        return "urgent"
    if signal >= 0.60:
        return "high"
    if signal >= 0.30:
        return "normal"
    return "low"


def policy_action(category, priority, missing_info, angry, high_value):
    """The action Copperline's support policy prescribes.

    The fixture uses this with the true category to label tickets; the
    engineered pipeline uses the same rules with its predicted category,
    plus guardrails the policy alone does not provide.
    """
    if priority == "urgent":
        return "escalate-to-human"
    if missing_info and priority in ("low", "normal"):
        return "request-info"
    if priority == "high":
        return "escalate-to-human" if (angry or high_value) else "route-to-team"
    if high_value and category in ("billing", "returns"):
        return "escalate-to-human"
    if category in ("technical", "returns"):
        return "route-to-team"
    if category == "account" and angry:
        return "route-to-team"
    return "auto-reply"


def _model_scores(rng, true_category, ambiguous, noisy):
    """Simulated classifier scores: usually right, honestly unsure on hard tickets."""
    if ambiguous:
        true_weight = rng.uniform(0.9, 2.0)
    elif noisy:
        true_weight = rng.uniform(1.3, 2.8)
    else:
        true_weight = rng.uniform(2.0, 4.5)
    weights = {c: rng.uniform(0.05, 0.7) for c in CATEGORIES if c != true_category}
    if ambiguous:
        # A rival category gets a real share -- sometimes it wins outright.
        rival = rng.choice([c for c in CATEGORIES if c != true_category])
        weights[rival] = rng.uniform(0.6, 1.6)
    weights[true_category] = true_weight
    total = sum(weights.values())
    scores = {c: round(w / total, 4) for c, w in weights.items()}
    # Renormalise after rounding so scores sum to 1.0 (within float dust).
    drift = round(1.0 - sum(scores.values()), 4)
    scores[true_category] = round(scores[true_category] + drift, 4)
    return {c: scores[c] for c in CATEGORIES}


def generate_tickets():
    """Return the frozen list of 240 ticket dicts, sorted by ticket id."""
    rng = random.Random(SEED)
    tickets = []
    serial = 0
    for category in CATEGORIES:
        for _ in range(TICKETS_PER_CATEGORY):
            serial += 1
            ambiguous = rng.random() < 0.25
            noisy = rng.random() < 0.20
            missing_info = rng.random() < 0.12
            angry = rng.random() < 0.15
            high_value = category in ("billing", "returns") and rng.random() < 0.30
            cache_hit = rng.random() < 0.30
            urgency = round(rng.betavariate(2.0, 2.4), 4)
            priority = _priority_from_signal(urgency)
            if rng.random() < 0.08:
                # Human labelling noise: one step up or down.
                idx = PRIORITIES.index(priority)
                idx = max(0, min(len(PRIORITIES) - 1, idx + rng.choice([-1, 1])))
                priority = PRIORITIES[idx]
            keyword = rng.choice(KEYWORDS[category])
            text = rng.choice(TEMPLATES[category]).format(kw=keyword)
            keywords = [keyword]
            if ambiguous:
                decoy_category = rng.choice([c for c in CATEGORIES if c != category])
                decoy = rng.choice(KEYWORDS[decoy_category])
                if rng.random() < 0.7:
                    lead = rng.choice(DECOY_LEADS).format(decoy=decoy)
                    body = text if text.startswith("I ") else text[0].lower() + text[1:]
                    text = lead + body
                    keywords = [decoy, keyword]
                else:
                    text = text + f" (Not the {decoy} again, I hope.)"
                    keywords = [keyword, decoy]
            if noisy:
                # A typo'd keyword: present in spirit, invisible to exact match.
                text = text.replace(keyword, keyword[:-1] + keyword[-1] * 2, 1)
                keywords = [k for k in keywords if k != keyword]
            if missing_info:
                text += " I do not have the order number handy."
            tickets.append({
                "id": f"T-{serial:03d}",
                "text": text,
                "keywords": keywords,
                "true_category": category,
                "true_priority": priority,
                "true_action": policy_action(
                    category, priority, missing_info, angry, high_value),
                "urgency_signal": urgency,
                "missing_info": missing_info,
                "angry": angry,
                "high_value": high_value,
                "ambiguous": ambiguous,
                "noisy": noisy,
                "cache_hit": cache_hit,
                "model_scores": _model_scores(rng, category, ambiguous, noisy),
            })
    _assign_splits(tickets)
    return sorted(tickets, key=lambda t: t["id"])


def _assign_splits(tickets):
    """Stratified split: 20 golden + 20 held-back per category, seeded."""
    rng = random.Random(SEED + 1)
    for category in CATEGORIES:
        group = [t for t in tickets if t["true_category"] == category]
        order = list(range(len(group)))
        rng.shuffle(order)
        for rank, pos in enumerate(order):
            group[pos]["split"] = "golden" if rank < 20 else "held-back"


def golden(tickets):
    return [t for t in tickets if t["split"] == "golden"]


def held_back(tickets):
    return [t for t in tickets if t["split"] == "held-back"]


def canonical_json(tickets):
    return json.dumps(tickets, sort_keys=True, separators=(",", ":"))


def fixture_hash(tickets):
    """SHA-256 of the canonical JSON serialization of the whole fixture."""
    return hashlib.sha256(canonical_json(tickets).encode("utf-8")).hexdigest()


# Recorded at build time; validate.py recomputes and compares.
FIXTURE_SHA256 = "37c5bd68c115880410ce64985d826195c222c65def33dde2df3ec122d8e79e0e"


def describe(tickets):
    lines = [
        f"tickets: {len(tickets)} "
        f"(golden {len(golden(tickets))}, held-back {len(held_back(tickets))})",
        "per category: " + ", ".join(
            f"{c}={n}" for c, n in sorted(
                Counter(t['true_category'] for t in tickets).items())),
        "true priority: " + ", ".join(
            f"{p}={n}" for p, n in sorted(
                Counter(t['true_priority'] for t in tickets).items())),
        "true action: " + ", ".join(
            f"{a}={n}" for a, n in sorted(
                Counter(t['true_action'] for t in tickets).items())),
        f"ambiguous: {sum(t['ambiguous'] for t in tickets)}, "
        f"noisy: {sum(t['noisy'] for t in tickets)}, "
        f"missing-info: {sum(t['missing_info'] for t in tickets)}, "
        f"cache-hit candidates: {sum(t['cache_hit'] for t in tickets)}",
        f"fixture SHA-256: {fixture_hash(tickets)}",
    ]
    return lines
