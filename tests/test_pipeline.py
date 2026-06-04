# PROMPT: pipeline schema and geometry unit tests
# CHANGES MADE: emitter session_seq test

from pipeline.schemas import EVENT_TYPES, StoreEvent, EventMetadata
from pipeline.zones import point_in_polygon, line_crossed


def test_polygon():
    sq = [[0, 0], [1, 0], [1, 1], [0, 1]]
    assert point_in_polygon(0.5, 0.5, sq)


def test_line_in():
    assert line_crossed((0.5, 0.3), (0.5, 0.4), [[0.4, 0.35], [0.6, 0.35]], "down") == "in"


def test_schema():
    assert len(EVENT_TYPES) == 8


def test_emit():
    from datetime import datetime, timezone
    from pipeline.emit import EventEmitter

    em = EventEmitter("S", "C", datetime(2026, 3, 3, 14, 0, tzinfo=timezone.utc))
    s = em.get_session("1")
    em.emit(s, "ENTRY", 0, 15.0)
    assert em.events[0].event_type == "ENTRY"
