"""Small, separate recording queue; expected outcomes never enter model input."""

from copy import deepcopy


_CASES = (
    {
        "id": "C01",
        "source": "website",
        "text": "Need SEO.",
        "name": "Taylor Demo",
        "email": "warm.c01@example.com",
        "company": "Northstar Studio",
        "consent": True,
        "expected_category": "WARM",
    },
    {
        "id": "C02",
        "source": "instagram",
        "text": "Just browsing",
        "sender": "recording-cold-02",
        "expected_category": "COLD",
    },
    {
        "id": "C03",
        "source": "website",
        "text": (
            "I'm the founder of Northstar Commerce. We need SEO support, have a "
            "budget of USD 2,500, and want to start next week."
        ),
        "name": "Mira Shah",
        "email": "hot.c03@example.com",
        "company": "Northstar Commerce",
        "consent": True,
        "expected_category": "HOT",
    },
    {
        "id": "C04",
        "source": "crm",
        "text": (
            "I'm unhappy about my complaint and want a human representative to "
            "help resolve it."
        ),
        "name": "Casey Demo",
        "email": "review.c04@example.com",
        "company": "Sample CRM Account",
        "crm_id": "recording-review-c04",
        "consent": True,
        "expected_review": True,
    },
)


def public_recording_queue():
    """Return intake-only fields. Expected outcomes are intentionally omitted."""
    return [
        {key: deepcopy(value) for key, value in case.items() if not key.startswith("expected_")}
        for case in _CASES
    ]


def expected_for_event(event_id: str):
    """Look up protected assessment metadata after actual inference completes."""
    parts = (event_id or "").split(":", 2)
    if len(parts) < 3 or parts[0] != "prewise-recording":
        return None
    case_id = parts[1]
    return next((case for case in _CASES if case["id"] == case_id), None)


def assess_recording_case(case, result):
    """Compare the actual completed decision with protected expectations."""
    if not case:
        return None
    if case.get("expected_review"):
        passed = (
            result.get("route") == "review"
            and result.get("model", {}).get("provider") == "rules"
            and not result.get("model", {}).get("attempts")
        )
        return {
            "status": "pass" if passed else "mismatch",
            "expected_scenario": "human review before inference",
        }
    passed = result.get("score", {}).get("category") == case.get("expected_category")
    return {
        "status": "pass" if passed else "mismatch",
        "expected_scenario": "classification checked after processing",
    }
