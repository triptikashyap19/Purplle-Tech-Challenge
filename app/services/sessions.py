from app.models.db_models import EventRecord


def unique_session_visitors(events: list[EventRecord]) -> set[str]:
    visitors: set[str] = set()
    for e in events:
        if e.event_type in ("ENTRY", "REENTRY"):
            visitors.add(e.visitor_id)
    return visitors
