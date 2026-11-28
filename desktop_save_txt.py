"""Open the operating system's Save As dialog for the local workspace."""

import json
from pathlib import Path
import sys
import tkinter
from tkinter import filedialog


def main() -> None:
    payload = json.load(sys.stdin)
    serbian = payload.get("lang") == "sr"
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        path = filedialog.asksaveasfilename(
            parent=root,
            title="Sačuvaj kao TXT" if serbian else "Зачувај како TXT",
            initialfile=payload["name"],
            defaultextension=".txt",
            filetypes=[("Tekstualna datoteka" if serbian else "Текстуална датотека", "*.txt")],
        )
    finally:
        root.destroy()
    if path:
        Path(path).write_text(payload["text"], encoding="utf-8")
    print(json.dumps({"saved": bool(path)}))


if __name__ == "__main__":
    main()
