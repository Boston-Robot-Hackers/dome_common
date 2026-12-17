#!/usr/bin/env python3
# files — where DOME keeps its data, and how to write a file others may be reading
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license

import os
import uuid
from pathlib import Path


def dome_home() -> Path:
    """The folder DOME keeps its data in: `$DOME_HOME`, or `~/.dome` if unset."""
    return Path(os.environ.get("DOME_HOME") or "~/.dome").expanduser()


def write_text_safely(path: str | Path, text: str) -> None:
    """Replace `path` in one step: a reader sees the old text or the new."""
    write_bytes_safely(path, text.encode())


def write_bytes_safely(path: str | Path, content: bytes) -> None:
    """Replace `path` in one step: a reader sees the old content or the new.

    The content goes to a new file in the same folder, which then takes the name.
    Same folder, because a rename is one step only within a filesystem.
    """
    path = Path(path)
    unfinished = path.with_name(f".{path.name}.{uuid.uuid4().hex}")
    try:
        unfinished.write_bytes(content)
        unfinished.replace(path)
    finally:
        unfinished.unlink(missing_ok=True)
