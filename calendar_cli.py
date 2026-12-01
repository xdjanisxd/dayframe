"""Command-line access to local calendar events."""

import argparse
import json
import sqlite3
from datetime import date

from calendar_store import add_event, delete_event, list_events, update_event


def _event_arguments(command):
    command.add_argument("day", metavar="DATE", help="Event date (YYYY-MM-DD)")
    command.add_argument("start", metavar="START", help="Start time (HH:MM)")
    command.add_argument("end", metavar="END", help="End time (HH:MM)")
    command.add_argument("title", metavar="TITLE", help="Event title")
    command.add_argument("--notes", default="", metavar="NOTES", help="Event notes")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Manage local calendar events.")
    parser.add_argument("--json", action="store_true", help="Print the result as JSON.")
    commands = parser.add_subparsers(dest="command", required=True)

    listing = commands.add_parser("list", help="List a day's events.")
    listing.add_argument(
        "day", nargs="?", default=date.today().isoformat(), metavar="DATE",
        help="Date to list (YYYY-MM-DD). Defaults to today.",
    )

    _event_arguments(commands.add_parser("add", help="Add an event."))

    update = commands.add_parser("update", help="Update an event.")
    update.add_argument("event_id", type=int, metavar="ID", help="Event ID")
    _event_arguments(update)

    delete = commands.add_parser("delete", help="Delete an event.")
    delete.add_argument("event_id", type=int, metavar="ID", help="Event ID")

    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            result = list_events(args.day)
        elif args.command == "add":
            result = add_event(args.day, args.start, args.end, args.title, args.notes)
            message = f"Event added ({result['id']})."
        elif args.command == "update":
            result = update_event(
                args.event_id, args.day, args.start, args.end, args.title, args.notes
            )
            message = f"Event updated ({result['id']})."
        elif delete_event(args.event_id):
            result = {"id": args.event_id, "deleted": True}
            message = f"Event deleted ({args.event_id})."
        else:
            raise ValueError(f"Event with ID {args.event_id} was not found.")
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")

    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    elif args.command == "list":
        if not result:
            print(f"No events on {args.day}.")
        for event in result:
            print(f"{event['id']}  {event['start']}–{event['end']}  {event['title']}")
            for line in event["notes"].splitlines():
                print(f"   {line}")
    else:
        print(message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
