"""Site engine: scrape a site from a short settings file instead of a hand-written script.

    site_configs/keyword/<script>.toml   settings for the keyword (and Cloud) pipeline
    site_configs/alldata/<script>.toml   settings for the All Data pipeline
    site_configs/platforms/<name>.toml   shared templates for sites on the same platform

The worker uses the engine when a settings file exists for the site's script, and the old
script otherwise. How to write settings: site_configs/README.md.
Developer commands: `python -m site_engine check | try | compare` (see __main__.py).
"""

from site_engine.config import STANDARD_COLUMNS, SiteConfig, load_site_config
from site_engine.engine import EngineServices, RunResult, RunStats, SiteRunner
from site_engine.errors import ConfigError, SiteBlockedError, SiteDownError, SiteEngineError, SiteLayoutError
from site_engine.registry import all_config_paths, config_path, find_site_config

__all__ = [
    "STANDARD_COLUMNS", "SiteConfig", "load_site_config",
    "EngineServices", "RunResult", "RunStats", "SiteRunner",
    "ConfigError", "SiteBlockedError", "SiteDownError", "SiteEngineError", "SiteLayoutError",
    "all_config_paths", "config_path", "find_site_config",
]
