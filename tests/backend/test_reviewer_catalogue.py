from backend.reviewer import SAMPLES, TICKET_NUMBERS, EXTRA_CASES, sample_source
from backend.domain import SimulatedWebsite, SimulatedCRM, SimulatedInstagram, DM


def test_reviewer_catalogue_has_unique_tickets_and_valid_sources():
    assert len(TICKET_NUMBERS) >= 30
    assert len(set(TICKET_NUMBERS.values())) == len(TICKET_NUMBERS)
    assert {sample_source(key) for key in TICKET_NUMBERS} == {"website", "instagram", "crm"}
    for key in TICKET_NUMBERS:
        body = SAMPLES[key][1]
        contact = EXTRA_CASES.get(key, {})
        common = dict(event_id="reviewer-" + key)
        source = sample_source(key)
        if source == "instagram":
            SimulatedInstagram(**common, sender=contact.get("sender", "synthetic-reviewer"),
                message=DM(text=body), email=contact.get("email", "demo.instagram@example.invalid"))
        elif source == "crm":
            SimulatedCRM(**common, crm_id=contact.get("crm_id", key), enquiry=body,
                email=contact.get("email"), name=contact.get("name"), consent=True)
        else:
            SimulatedWebsite(**common, enquiry=body, email=contact.get("email"),
                name=contact.get("name"), company=contact.get("company"), consent=True)
