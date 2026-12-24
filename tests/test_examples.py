"""Runs every example in EXAMPLES.md and compares what it prints with the page."""

import contextlib
import io
import re
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "EXAMPLES.md"


def test_examples_print_what_the_page_shows():
    text = PAGE.read_text(encoding="utf-8")
    examples = re.findall(r"## (.+?)\n+```python\n(.+?)```\n+```text\n(.+?)```", text, re.S)
    assert len(examples) == text.count("```python") >= 8
    names = {}
    for title, code, shown in examples:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            exec(code, names)
        assert printed.getvalue().rstrip() == shown.rstrip(), title
