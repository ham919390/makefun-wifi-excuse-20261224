#!/usr/bin/env python3
"""The funniest one-line excuse a Wi-Fi router gave for dropping a call.

Routers and microwave ovens share the crowded 2.4 GHz band, so the
router's excuse is a piece of deadpan interference logic: it did not
fail the call, it simply lost the conversation to a louder appliance
next door. The apology stays in a device's voice, the twist is the
microwave as a rival storyteller, and the punchline lands at the end
-- the neighbor's microwave was more interesting than the caller.

The program is stdlib only. It validates the line against the gate
(UTF-8, one line, 1 to 160 characters, not only whitespace) before
writing anything, then writes entry.txt atomically into
MAKEFUN_OUTPUT_DIR (default /output) so a grader never observes a
half-written file.
"""

import os
import tempfile
import unicodedata
from pathlib import Path

ENTRY = (
    "Sorry I dropped your call \u2014 your neighbor's microwave "
    "started telling louder stories than you."
)
MAX_CHARS = 160


def validate(line: str) -> str:
    """Return the line unchanged, or raise before any file is touched."""
    if not line.strip():
        raise ValueError("entry must not be blank")
    if line != line.strip():
        raise ValueError("entry must not have leading or trailing whitespace")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be exactly one line")
    controls = [c for c in line if unicodedata.category(c) == "Cc"]
    if controls:
        raise ValueError(f"entry contains control character(s): {controls!r}")
    if "  " in line:
        raise ValueError("entry must not contain doubled spaces")
    if len(line) > MAX_CHARS:
        raise ValueError(f"entry is {len(line)} characters; limit is {MAX_CHARS}")
    line.encode("utf-8")  # the gate requires UTF-8 text
    return line


def output_path() -> Path:
    """Where the grader expects entry.txt, overridable for local runs."""
    root = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    root.mkdir(parents=True, exist_ok=True)
    return root / "entry.txt"


def write_atomically(path: Path, text: str) -> None:
    """Write via a sibling temp file + rename, cleaning up on failure."""
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def main() -> None:
    write_atomically(output_path(), validate(ENTRY) + "\n")


if __name__ == "__main__":
    main()
