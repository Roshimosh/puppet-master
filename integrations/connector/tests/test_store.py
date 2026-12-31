"""The queue on disk: numbered without holes, kept until the backend has it, and never larger than its limit."""

from conftest import queued

from puppet_connector.store import Store

LOST = {"reason": "connector_restarted", "first_lost_sequence": None, "lost_count": None}


def add(store, n, at=1_800_000_000.0):
    for _ in range(n):
        store.add("events.lost", LOST, at=at)


def test_events_are_numbered_and_survive_a_restart(tmp_path):
    s = Store(tmp_path / "q.db")
    add(s, 3)
    stream = s.stream_id
    s.confirm(2)
    s.close()
    s = Store(tmp_path / "q.db")
    assert (s.stream_id, s.first, s.last, [n for n, _ in s.after(0)]) == (stream, 3, 3, [3])
    s.confirm(3)
    add(s, 1)
    assert (s.first, s.last) == (4, 4)
    s.close()


def test_an_empty_queue(store):
    assert (store.first, store.last, store.after(0)) == (1, 0, [])


def test_a_confirmation_from_nowhere_changes_nothing(store):
    add(store, 2)
    store.confirm(99)
    add(store, 1)
    assert store.last == 3


def test_a_full_queue_drops_the_oldest_and_says_so(store):
    add(store, 100)
    store.trim(now=1_800_000_000.0, max_bytes=sum(len(b) for _, b in store.after(0)) // 2)
    events = queued(store)
    first = events[0]
    assert (first["type"], first["payload"]["reason"], first["payload"]["first_lost_sequence"]) == ("events.lost", "buffer_full", 1)
    assert first["payload"]["lost_count"] == first["sequence"] and store.last == 100 and 45 <= len(events) <= 55
    store.trim(now=1_800_000_000.0, max_bytes=1000)  # a second loss covers the first
    assert queued(store)[0]["payload"]["first_lost_sequence"] == 1


def test_events_older_than_a_day_are_dropped(store):
    add(store, 2, at=1_800_000_000.0 - 90_000)
    add(store, 1)
    store.trim(now=1_800_000_000.0)
    assert [(e["sequence"], e["payload"]["reason"]) for e in queued(store)] == [(2, "buffer_full"), (3, "connector_restarted")]
