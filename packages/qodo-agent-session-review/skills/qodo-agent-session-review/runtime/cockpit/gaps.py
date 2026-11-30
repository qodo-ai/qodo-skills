"""What the default Work Package layout still shows empty, so the skill fills every widget before handing over.
A thin wrapper over the stored widget data schema (cockpit.widget_schema, runtime/schema/widget-data.json)."""
from __future__ import annotations

import json
from pathlib import Path


def result(sdir: Path) -> dict:
    from .widget_schema import validate
    return validate(json.loads((sdir / "review-data.json").read_text()), sdir)


def gaps(sdir: Path) -> list[dict]:
    """One row per empty agent-written field: page, widget, what to write and the command that takes it.
    `optional` rows may stay empty only after the sources were searched and hold nothing for them."""
    from .widget_schema import gap_rows
    return gap_rows(result(sdir))


def unavailable(sdir: Path) -> list[dict]:
    """The Qodo reads that failed every step of their chain (or weren't recorded), each step with its reason."""
    from .widget_schema import gap_rows
    data = json.loads((sdir / "review-data.json").read_text())
    return gap_rows(result(sdir), ("unavailable", "unrecorded") if data.get("product") else ("unavailable",))
