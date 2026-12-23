"""Selector mini-language used in the settings files.

    css:div.card h3 a          CSS selector (also the default when no prefix is given)
    xpath://a[@rel='next']     XPath
    text:Item Location         element whose own text contains this text
    link:Next                  link whose full text is exactly this
    partial:Next               link whose text contains this

Add ` @name` at the end to read an attribute instead of the text:

    css:h3 a @href             -> the href of the first matching element
    css:img @src

Inside a lot card, XPaths are always read *relative to the card*: `//b` becomes `.//b`.
(Legacy scripts often forgot the dot and copied the first card's value into every row.)
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from site_engine.errors import ConfigError

_KINDS = ("css", "xpath", "text", "link", "partial")
_ATTR_RE = re.compile(r"\s+@([A-Za-z_:][\w:.-]*)$")


@dataclass(frozen=True)
class Locator:
    kind: str  # one of _KINDS
    value: str
    attr: str | None = None  # read this attribute instead of the text

    @property
    def raw(self) -> str:
        return f"{self.kind}:{self.value}" + (f" @{self.attr}" if self.attr else "")

    def __str__(self) -> str:  # used in error messages
        return self.raw

    def selenium(self, relative: bool = False) -> tuple[str, str]:
        """Return the (By, value) pair for Selenium; `relative` = search inside an element."""
        if self.kind == "css":
            return "css selector", self.value
        if self.kind == "link":
            return "link text", self.value
        if self.kind == "partial":
            return "partial link text", self.value
        if self.kind == "text":
            literal = _xpath_literal(self.value)
            prefix = ".//" if relative else "//"
            return "xpath", f"{prefix}*[text()[contains(normalize-space(.), {literal})]]"
        value = self.value  # xpath
        if relative and value.startswith("/"):
            value = "." + value
        return "xpath", value


def parse_locator(text: str, where: str = "") -> Locator:
    """Parse `kind:value [@attr]`. `where` names the settings key for error messages."""
    if not isinstance(text, str) or not text.strip():
        raise ConfigError(f"{where}: selector must be a non-empty text")
    raw = text.strip()
    attr = None
    m = _ATTR_RE.search(raw)
    if m:
        attr = m.group(1)
        raw = raw[: m.start()].rstrip()
    kind, sep, value = raw.partition(":")
    if not sep or kind not in _KINDS:
        kind, value = "css", raw  # plain CSS without a prefix
    value = value.strip()
    if not value:
        raise ConfigError(f"{where}: selector {text!r} has no value after '{kind}:'")
    return Locator(kind=kind, value=value, attr=attr)


def parse_locators(value: object, where: str = "") -> tuple[Locator, ...]:
    """One selector or a list of fallbacks (tried in order)."""
    if isinstance(value, str):
        return (parse_locator(value, where),)
    if isinstance(value, list) and value:
        return tuple(parse_locator(v, f"{where}[{i}]") for i, v in enumerate(value))
    raise ConfigError(f"{where}: expected a selector or a list of selectors")


def _xpath_literal(s: str) -> str:
    if "'" not in s:
        return f"'{s}'"
    if '"' not in s:
        return f'"{s}"'
    parts = s.split("'")
    return "concat(" + ", \"'\", ".join(f"'{p}'" for p in parts) + ")"
