"""Read field values from a lot card or a detail page.

For every field, in this order:
    1. source:  selectors (first one that finds something) | other fields (`from`, first with a value) | a constant (`value`)
    2. regex:   keep group 1 (or the whole match); no match -> empty
    3. hook:    a named helper from hooks.py
    4. date:    parse with the given formats and write as `date_output` (default MM/DD/YYYY)
    5. default: used when the result is empty
A field marked `required` that ends up empty makes the engine skip that card.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Callable

from site_engine.config import FieldSpec
from site_engine.hooks import HOOKS
from site_engine.locator import Locator

# read(locator, within) -> text (or attribute) of the first match, or None when nothing matches.
Reader = Callable[[Locator, Any], "str | None"]

_SPACES = re.compile(r"\s+")


def read_fields(
    specs: dict[str, FieldSpec],
    reader: Reader,
    within: Any,
    known: dict[str, str] | None = None,
) -> tuple[dict[str, str], list[str]]:
    """Return (values, names of required fields that came out empty)."""
    values: dict[str, str] = dict(known or {})
    missing: list[str] = []
    for spec in _in_read_order(specs):
        value = finish_value(spec, _source_value(spec, reader, within, values))
        values[spec.name] = value
        if spec.required and not value:
            missing.append(spec.name)
    return values, missing


def finish_value(spec: FieldSpec, raw: str | None) -> str:
    """Apply regex -> hook -> date -> default to a raw value."""
    text = _SPACES.sub(" ", raw or "").strip()
    if text and spec.regex is not None:
        m = spec.regex.search(text)
        text = (m.group(1) if m and m.groups() else m.group(0) if m else "").strip()
    if text and spec.hook:
        text = HOOKS[spec.hook](text).strip()
    if text and spec.date_formats:
        text = _parse_date(text, spec.date_formats, spec.date_output)
    return text or spec.default


def _source_value(spec: FieldSpec, reader: Reader, within: Any, values: dict[str, str]) -> str | None:
    if spec.value is not None:
        return spec.value
    if spec.source is not None:
        return next((values[n] for n in spec.source if values.get(n)), "")
    for locator in spec.find:
        found = reader(locator, within)
        if found is not None and found.strip():
            return found
    return None


def _in_read_order(specs: dict[str, FieldSpec]) -> list[FieldSpec]:
    direct = [s for s in specs.values() if s.source is None]
    derived = [s for s in specs.values() if s.source is not None]
    return direct + derived


def _parse_date(text: str, formats: tuple[str, ...], output: str) -> str:
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).strftime(output)
        except ValueError:
            continue
    return ""
