"""Add Dayframe to the current user's Linux applications menu."""
import os
from pathlib import Path


def desktop_arg(value):
    # Escape Exec quoting first, then desktop-entry string escapes.
    value = str(value).replace("%", "%%")
    for character in ('\\', '"', "`", "$"):
        value = value.replace(character, "\\" + character)
    return '"' + value.replace("\\", "\\\\") + '"'


if __name__ == "__main__":
    data = Path(os.environ.get("XDG_DATA_HOME", ""))
    if not data.is_absolute():
        data = Path.home() / ".local/share"
    target = data / "applications" / "dayframe.desktop"
    target.parent.mkdir(parents=True, exist_ok=True)
    launcher = Path(__file__).resolve().with_name("takvim")
    target.write_text(
        "[Desktop Entry]\nType=Application\nName=Dayframe\n"
        "Comment=Plan your day with a local calendar\n"
        f"Exec={desktop_arg(launcher)}\n"
        "Icon=x-office-calendar\nTerminal=false\nCategories=Office;Calendar;\n",
        encoding="utf-8",
    )
    target.with_name("yerel-takvim.desktop").unlink(missing_ok=True)
    print(target)
