#!/usr/bin/env python3
# test_files.py — dome_home and safe file writing
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license

import ast
import sys
import threading
from pathlib import Path

import pytest

from dome_common.files import dome_home, write_text_safely

PACKAGE_DIR = Path(__file__).parent.parent / "dome_common"


@pytest.mark.parametrize("unset", [None, ""])
def test_home_defaults_to_dot_dome(monkeypatch, unset):
    if unset is None:
        monkeypatch.delenv("DOME_HOME", raising=False)
    else:
        monkeypatch.setenv("DOME_HOME", unset)
    assert dome_home() == Path.home() / ".dome"


def test_home_is_dome_home_when_set(monkeypatch, tmp_path):
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    assert dome_home() == tmp_path
    monkeypatch.setenv("DOME_HOME", "~/elsewhere")
    assert dome_home() == Path.home() / "elsewhere"


def test_write_creates_then_replaces(tmp_path):
    path = tmp_path / "a.yaml"
    write_text_safely(path, "one")
    write_text_safely(str(path), "two")
    assert path.read_text() == "two"
    assert list(tmp_path.iterdir()) == [path]


def test_failed_write_keeps_the_old_file_and_leaves_no_other(tmp_path, monkeypatch):
    path = tmp_path / "a.yaml"
    path.write_text("old")

    def fail(_self, _target):
        raise OSError("disk full")

    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(OSError, match="disk full"):
        write_text_safely(path, "new")
    assert path.read_text() == "old"
    assert list(tmp_path.iterdir()) == [path]


def test_a_reader_never_sees_a_partial_file(tmp_path):
    path = tmp_path / "a.yaml"
    text = "x" * 1_000_000
    write_text_safely(path, text)
    is_done = threading.Event()

    def keep_writing():
        for _ in range(50):
            write_text_safely(path, text)
        is_done.set()

    writer = threading.Thread(target=keep_writing)
    writer.start()
    sizes = set()
    while not is_done.is_set():
        sizes.add(len(path.read_text()))
    writer.join()
    assert sizes == {len(text)}


def test_it_imports_only_the_standard_library():
    for source in PACKAGE_DIR.glob("*.py"):
        for node in ast.walk(ast.parse(source.read_text())):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                assert top in sys.stdlib_module_names or top == "dome_common", name
