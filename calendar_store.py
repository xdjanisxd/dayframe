"""Local SQLite storage for calendar events."""

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, time
from pathlib import Path


def database_path():
    """Return the path to the database in the user's data directory."""
    data_home = Path(os.environ.get("XDG_DATA_HOME", ""))
    if not data_home.is_absolute():
        data_home = Path.home() / ".local" / "share"
    return data_home / "calender" / "events.sqlite3"


@contextmanager
def _database():
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    day TEXT NOT NULL,
                    start TEXT NOT NULL,
                    end TEXT NOT NULL,
                    title TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT ''
                )
                """
            )
            yield connection
    finally:
        connection.close()


def _validate_day(day):
    try:
        if date.fromisoformat(day).isoformat() == day:
            return
    except (TypeError, ValueError):
        pass
    raise ValueError("Enter the date in YYYY-MM-DD format.")


def _validate_time(value):
    try:
        parsed = time.fromisoformat(value)
        if parsed.tzinfo is None and parsed.isoformat(timespec="minutes") == value:
            return
    except (TypeError, ValueError):
        pass
    raise ValueError("Enter the time in HH:MM format.")


def _event_fields(day, start, end, title, notes):
    _validate_day(day)
    _validate_time(start)
    _validate_time(end)
    if end <= start:
        raise ValueError("The end time must be after the start time.")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Enter a title for the event.")
    if not isinstance(notes, str):
        raise ValueError("Event notes must be text.")
    return dict(day=day, start=start, end=end, title=title.strip(), notes=notes)


def _validate_id(event_id):
    if type(event_id) is not int or not 1 <= event_id <= 2**63 - 1:
        raise ValueError("Enter a valid event ID.")


def list_events(day):
    """Return a day's events in chronological order."""
    _validate_day(day)
    with _database() as connection:
        rows = connection.execute(
            "SELECT id, day, start, end, title, notes FROM events "
            "WHERE day = ? ORDER BY start, end, id",
            (day,),
        )
        return [dict(row) for row in rows]


def month_event_days(year, month):
    """Return the day numbers with events in the requested month."""
    prefix = date(year, month, 1).isoformat()[:7]
    with _database() as connection:
        rows = connection.execute(
            "SELECT DISTINCT day FROM events WHERE day BETWEEN ? AND ?",
            (prefix + "-01", prefix + "-31"),
        )
        return {int(row["day"][-2:]) for row in rows}


def add_event(day, start, end, title, notes=""):
    """Create an event and return its saved fields."""
    fields = _event_fields(day, start, end, title, notes)
    with _database() as connection:
        cursor = connection.execute(
            "INSERT INTO events (day, start, end, title, notes) "
            "VALUES (:day, :start, :end, :title, :notes)",
            fields,
        )
        return dict(id=cursor.lastrowid, **fields)


def update_event(event_id, day, start, end, title, notes=""):
    """Replace an event's fields and return the updated event."""
    _validate_id(event_id)
    event = dict(id=event_id, **_event_fields(day, start, end, title, notes))
    with _database() as connection:
        cursor = connection.execute(
            "UPDATE events SET day = :day, start = :start, end = :end, "
            "title = :title, notes = :notes WHERE id = :id",
            event,
        )
        if not cursor.rowcount:
            raise ValueError(f"Event {event_id} was not found.")
        return event


def delete_event(event_id):
    """Delete an event, returning whether it existed."""
    _validate_id(event_id)
    with _database() as connection:
        cursor = connection.execute("DELETE FROM events WHERE id = ?", (event_id,))
        return cursor.rowcount > 0
