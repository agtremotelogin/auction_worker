"""Error types raised by the site engine.

The class name ends up in Temporal (`ErrorTypes` filter and the report panel), so each name
says *what kind* of problem it is:

* ConfigError      - the site's settings file is wrong (our side; fix the .toml).
* SiteLayoutError  - the page no longer matches the settings (the site changed; update selectors).
* SiteBlockedError - the site showed a bot check / block page (Cloudflare, CloudFront 403...).
"""

from __future__ import annotations


class SiteEngineError(Exception):
    """Base class for all site engine errors."""


class ConfigError(SiteEngineError):
    """A settings file is missing, unreadable or invalid."""


class SiteLayoutError(SiteEngineError):
    """An element the settings rely on was not found on the live page."""


class SiteBlockedError(SiteLayoutError):
    """The site answered with a bot check or block page instead of content."""
