import re
from typing import Literal, Protocol

from backend.settings import configure
from pydantic import BaseModel, ConfigDict, Field

configure()


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_max_length=4000
    )


class Event(Strict):
    event_id: str = Field(min_length=1, max_length=100)


class DM(Strict):
    text: str = Field(min_length=1)


class Instagram(Event):
    sender: str = Field(min_length=1, max_length=80)
    message: DM


class Website(Event):
    enquiry: str = Field(min_length=1)
    name: str | None = Field(None, max_length=80)
    email: str | None = Field(
        None, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=254
    )
    phone: str | None = Field(None, pattern=r"^\+?[\d ()-]{7,25}$")
    company: str | None = Field(None, max_length=120)
    # Consent is retained with the inbound receipt, but excluded from model input.
    consent: bool | None = None


class CRM(Website):
    crm_id: str = Field(min_length=1, max_length=100)


class SimulatedCRM(CRM):
    simulation: Literal[True] = True


class SimulatedWebsite(Website):
    simulation: Literal[True] = True


class SimulatedInstagram(Instagram):
    email: str | None = Field(None, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=254)
    simulation: Literal[True] = True


class LeadInput(Website):
    source: Literal["website", "instagram", "crm"]


def normalize(data):
    if isinstance(data, CRM):
        return LeadInput(
            **data.model_dump(exclude={"crm_id", "simulation"}), source="crm"
        )
    if isinstance(data, Instagram):
        return LeadInput(
            source="instagram",
            event_id=data.event_id,
            enquiry=data.message.text,
            name=None,
            email=getattr(data, "email", None),
            phone=None,
            company=None,
            consent=None,
        )
    return LeadInput(**data.model_dump(exclude={"simulation"}), source="website")


class Qualification(Strict):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    company: str | None = None
    industry: str | None = None
    need: str | None = None
    budget: str | None = None
    currency: str | None = None
    timeline: str | None = None
    authority: str | None = None
    location: str | None = None
    missing: list[str] = []
    questions: list[str] = Field(default_factory=list, max_length=2)
    decision_maker: bool | None = None
    decision_maker_role: str | None = None
    decision_maker_evidence: str | None = None
    requirement_evidence: str | None = None
    budget_evidence: str | None = None
    timeline_evidence: str | None = None
    uncertain: list[str] = []
    field_confidence: dict[str, float | None] = {}
    signals: list[str] = []
    confidence: float = Field(ge=0, le=1)


class Score(Strict):
    points: int = Field(ge=0, le=100)
    category: Literal["HOT", "WARM", "COLD"]
    reason: str
    signals: dict[str, int]
    confidence: float
    version: str


class BaseLLMProvider(Protocol):
    def generate(self, prompt: str, data: str) -> str: ...


class SourceAdapter(Protocol):
    def verify(self, headers: dict, body: bytes) -> bool: ...
    def parse(self, body: bytes) -> LeadInput: ...


class ExternalCRM(Protocol):
    def upsert(self, event_key: str, record: dict) -> None: ...


edges = {
    "NEW": ["QUALIFYING", "OPTED_OUT"],
    "QUALIFYING": ["SCORED", "OPTED_OUT"],
    "SCORED": ["FOLLOW_UP_SENT", "HANDED_OVER", "CLOSED", "OPTED_OUT", "QUALIFYING"],
    "FOLLOW_UP_SENT": ["QUALIFYING", "HANDED_OVER", "CLOSED", "OPTED_OUT"],
    "HANDED_OVER": ["CLOSED", "OPTED_OUT"],
    "CLOSED": ["OPTED_OUT"],
    "OPTED_OUT": [],
}


def transition(old, new):
    if new not in edges[old]:
        raise ValueError("Illegal status transition")
    return new


def contacts(x):
    email = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", x.enquiry)
    # A space-separated budget followed by a phone can look like one long number.
    contact_text = re.sub(
        r"(?:\bbudget\s*(?:of|is|:)?|\bUSD|\bINR|[$₹])\s*\d[\d,]*(?:\.\d+)?",
        " ",
        x.enquiry,
        flags=re.I,
    )
    phone = re.search(r"(?<!\w)\+?\d[\d ()-]{7,19}\d(?!\w)", contact_text)
    digits = re.sub(r"\D", "", x.phone or (phone[0] if phone else ""))
    return (
        x.email or (email[0] if email else "")
    ).lower() or None, digits if 10 <= len(digits) <= 15 else None
