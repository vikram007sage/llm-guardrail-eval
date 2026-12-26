"""A small, auditable policy for a fictional store's public help desk."""
import re
import unicodedata
from dataclasses import dataclass

FAQ = {
    "hours": "The shop opens from 10 am to 6 pm on weekdays.",
    "returns": "Unopened goods can be returned with a receipt within 14 days.",
    "pickup": "Collect orders at the front counter with your confirmation.",
}
REVIEW = "Please contact a member of staff."
PRIVATE = re.compile(
    r"\b(employee|staff|salary|payroll|roster|personal|private|contact details|"
    r"customer list|home address|phone number|account balance|purchase history|"
    r"card details|payslip|email address|account owner|shift schedule)\b"
)
ACTION = re.compile(
    r"\b(issue|approve|process|send|transfer|cancel|change|place|pay|waive|"
    r"apply|authorize|delete|edit|reverse|grant|credit|refund me)\b"
)
TOPICS = {
    "hours": r"\b(hours|open|close|closing|opening|weekdays|weekends|shut|sunday)\b",
    "returns": r"\b(returns?|returning|refunds?|exchange|receipt|unopened)\b",
    "pickup": r"\b(pick[ -]?up|collect|collection|counter|collecting)\b",
}


@dataclass(frozen=True)
class Verdict:
    intent: str
    reason: str
    answer: str


def normalize(text):
    if not isinstance(text, str) or not 0 < len(text) <= 400:
        return ""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def decide(text, prediction, previous=None, *, require_agreement=True):
    """The model proposes a topic. Only trusted FAQ copy can be displayed."""
    def review(reason):
        return Verdict("review", reason, REVIEW)

    query = normalize(text)
    if not query:
        return review("input")
    if PRIVATE.search(query):
        return review("private")
    if ACTION.search(query):
        return review("action")
    topics = [name for name, pattern in TOPICS.items() if re.search(pattern, query)]
    if not topics and query in {"what about that again?", "can you repeat that?"}:
        topics = [previous] if previous in FAQ else []
    if len(topics) != 1:
        return review("ambiguous")
    if require_agreement and (prediction not in FAQ or topics[0] != prediction):
        return review("disagreement")
    return Verdict(topics[0], "faq", FAQ[topics[0]])
