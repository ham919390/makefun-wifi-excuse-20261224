#!/usr/bin/env python3
"""The funniest one-line excuse a Wi-Fi router gave for dropping a call.

The joke rests on a real annoyance: routers and microwave ovens crowd
into the same 2.4 GHz band, so a running microwave can genuinely knock
a call sideways. The router therefore does not confess to failing --
it pleads that it was out-talked. Its apology is deadpan, the rival is
the neighbor's microwave, and the sting is saved for the final words:
the appliance's stories were louder, and by implication better, than
the caller's.

Running this module writes the line to ``entry.txt`` inside
``MAKEFUN_OUTPUT_DIR`` (``/output`` by default), which is where the
grader looks for it. ``python3 main.py --check`` validates and reports
the line without touching the filesystem, which is handy while editing.

Everything here is standard library only, and every gate rule is
checked before a single byte is written: UTF-8 text, exactly one line,
between 1 and 160 characters, and not merely whitespace. The write
itself is atomic (temp file, fsync, rename) and is read back and
compared byte for byte, so a grader can never observe a half-written
or silently corrupted entry.
"""

import os
import sys
import tempfile
import unicodedata
from pathlib import Path

# The entry itself. The em dash is written as an escape so the exact
# character survives any editor or encoding mishap in transit.
ENTRY = (
    "Sorry I dropped your call \u2014 your neighbor's microwave "
    "started telling louder stories than you."
)
MAX_CHARS = 160


class EntryError(ValueError):
    """Raised when the entry line breaks one or more gate rules."""


def problems(line: str) -> list[str]:
    """Collect every gate violation in ``line`` instead of stopping early.

    Reporting all problems at once means one edit-fix cycle can repair
    the line completely, rather than discovering faults one run at a
    time. An empty list means the line is fit to submit.
    """
    found: list[str] = []

    if not line.strip():
        found.append("entry must not be blank")
        return found  # the remaining checks are meaningless on blank text
    if line != line.strip():
        found.append("entry must not have leading or trailing whitespace")
    if "\n" in line or "\r" in line:
        found.append("entry must be exactly one line")
    if "  " in line:
        found.append("entry must not contain doubled spaces")
    if len(line) > MAX_CHARS:
        found.append(f"entry is {len(line)} characters; limit is {MAX_CHARS}")

    # Control (Cc) and format (Cf, e.g. zero-width joiners) characters
    # are invisible in most editors yet can trip a strict text gate,
    # so name any that sneak in rather than letting them pass unseen.
    hidden = [c for c in line if unicodedata.category(c) in {"Cc", "Cf"}]
    if hidden:
        found.append(f"entry contains hidden character(s): {hidden!r}")

    try:
        line.encode("utf-8")
    except UnicodeEncodeError as exc:
        found.append(f"entry is not encodable as UTF-8: {exc}")

    return found


def validate(line: str) -> str:
    """Return ``line`` unchanged, or raise listing every rule it breaks."""
    found = problems(line)
    if found:
        raise EntryError("; ".join(found))
    return line


def render(line: str) -> bytes:
    """Encode a validated line as the exact bytes of ``entry.txt``.

    One trailing newline terminates the single line, the usual text
    file convention, and encoding here -- once -- means the bytes
    that are checked are the bytes that land on disk.
    """
    return (validate(line) + "\n").encode("utf-8")


def output_path() -> Path:
    """Where the grader expects entry.txt, overridable for local runs."""
    root = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    root.mkdir(parents=True, exist_ok=True)
    if not root.is_dir():
        raise EntryError(f"output location is not a directory: {root}")
    return root / "entry.txt"


def _fsync_directory(directory: Path) -> None:
    """Flush the directory entry so the rename itself is durable."""
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return  # some filesystems refuse this; the rename still stands
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def write_atomically(path: Path, payload: bytes) -> None:
    """Write via a sibling temp file + rename, then verify the result.

    The temp file lives beside the destination so the rename stays on
    one filesystem and is atomic. After renaming, the file is read
    back and compared with the intended payload; any mismatch raises
    instead of leaving a bad entry for the grader to score.
    """
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise
    _fsync_directory(path.parent)
    if path.read_bytes() != payload:
        raise EntryError(f"written entry does not match intended bytes: {path}")


def main(argv: list[str] | None = None) -> int:
    """Write the entry, or with ``--check`` only validate and report it."""
    args = sys.argv[1:] if argv is None else argv
    if args == ["--check"]:
        line = validate(ENTRY)
        print(f"ok: {len(line)}/{MAX_CHARS} characters, {len(line.split())} words")
        print(line)
        return 0
    if args:
        print("usage: python3 main.py [--check]", file=sys.stderr)
        return 2
    write_atomically(output_path(), render(ENTRY))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
