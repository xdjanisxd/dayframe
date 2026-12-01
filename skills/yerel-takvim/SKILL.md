---
name: yerel-takvim
description: List, add, edit, or delete timed events in the local Dayframe app on the Linux desktop.
---

# Dayframe

Run commands as the same Linux user and with the same `XDG_DATA_HOME` setting as the desktop app. Commands also work while the app is closed. If the project has moved, update the CLI path below.

```sh
cli=/home/gifted/codes/calender/calendar_cli.py

python3 "$cli" --json list 2026-12-02
python3 "$cli" --json add 2026-12-02 09:00 10:30 "Project plan" --notes "Prepare the draft"
python3 "$cli" --json update 7 2026-12-02 10:00 11:30 "Project plan" --notes "Prepare the draft"
python3 "$cli" --json delete 7
```

- Use the user's local date in `YYYY-MM-DD` format and times in `HH:MM` format. The end time must be later than the start time on the same day.
- Before editing or deleting, list the relevant day and get the target record's `id`. Use that ID in place of the example `7`. If multiple records match, ask which one they mean.
- `update` replaces all fields. Preserve the date, times, title, and notes from the listing for any fields the user did not ask to change.
- Pass the title and notes as separate arguments. Read the successful command's JSON output. If the exit code is nonzero, report the result using standard error output.
