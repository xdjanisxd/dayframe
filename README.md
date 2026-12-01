# Dayframe

Dark-themed desktop calendar for Linux. Select a day in the monthly view to see, edit, and delete events by time. The interface and agent commands use the same local SQLite file. No background service is required.

## Opening on Linux

Open **Dayframe** from the applications menu. To install the launcher or refresh it after moving the project folder, run this command once from the project directory.

```sh
python3 masaustu_kisayolu.py
```

You can also launch it from the project directory with `./takvim`. The launcher uses the system Python by default. If PySide6 is not installed, you can set up a virtual environment in the project directory with these commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install PySide6
./takvim
```

## Agent access

The [skill file](skills/yerel-takvim/SKILL.md) contains commands for listing, adding, editing, and deleting events. You can copy the `yerel-takvim` folder to your agent's skills directory or give your agent the path to the file.

Data is stored in `$XDG_DATA_HOME/calender/events.sqlite3`. The default location is `~/.local/share/calender/events.sqlite3`.
