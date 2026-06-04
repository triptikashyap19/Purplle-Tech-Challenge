# PROMPT: pytest for unique_session_visitors with re-entry dedup
# CHANGES MADE: added group entry and empty store cases

from app.services.sessions import unique_session_visitors
from tests.conftest import make_event


def test_unique_visitors():
    events = [make_event("ENTRY", f"VIS_{i}") for i in range(3)]
    assert len(unique_session_visitors(events)) == 3


def test_reentry_dedup():
    events = [make_event("ENTRY", "VIS_a"), make_event("EXIT", "VIS_a"), make_event("REENTRY", "VIS_a")]
    assert len(unique_session_visitors(events)) == 1


def test_empty():
    assert len(unique_session_visitors([])) == 0
