"""Error types raised by the site engine.

The class name ends up in Temporal (`ErrorTypes` filter and the report panel), so each name
says *what kind* of problem it is:

* ConfigError      - the site's settings file is wrong (our side; fix the .toml).
* SiteLayoutError  - the page no longer matches the settings (the site changed; update selectors).
* SiteBlockedError - the site showed a bot check / block page (Cloudflare, CloudFront 403...).
* SiteDownError    - the site itself is broken or offline (502/503, Cloudflare 52x such as
                     "526: Invalid SSL certificate"). Nothing to fix on our side; retried next run.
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


class SiteDownError(SiteLayoutError):
    """The site answered with a server error page (it is down or misconfigured), not content."""


def is_stop_request(exc: BaseException) -> bool:
    """True for a stop/cancel from the host (Temporal's CancelledError: job cancelled or worker stopping).

    The engine catches broad errors in many places (stale elements, a bad lot page); those handlers
    must re-raise this one so a stop ends the run at once. Checked by name: the engine has no
    Temporal dependency.
    """
    return type(exc).__name__ == "CancelledError"
