"""Find the settings file for a site.

The DB names a script per site (SiteMaster.ScriptName / allDataScriptName) and the worker gets
it with the task. The settings file has the same name as that script, in the pipeline's folder:

    Scripts/wisconsinsurplus.py        ->  site_configs/keyword/wisconsinsurplus.toml
    AllDataScript/wisconsinsurplus.py  ->  site_configs/alldata/wisconsinsurplus.toml

Names match case-insensitively. No settings file (or `enabled = false`) = run the legacy script.
"""

from __future__ import annotations

from pathlib import Path

from site_engine.config import SiteConfig, load_site_config

# Legacy script folder (from the task) -> settings folder and pipeline.
FOLDERS = {"Scripts": "keyword", "AllDataScript": "alldata"}


def config_path(root: Path, script_folder: str, script_name: str) -> Path | None:
    """Path of the settings file for this script, or None when there is none."""
    sub = FOLDERS.get(script_folder)
    if sub is None:
        return None
    folder = Path(root) / sub
    stem = script_name[:-3] if script_name.lower().endswith(".py") else script_name
    exact = folder / f"{stem}.toml"
    if exact.is_file():
        return exact
    if folder.is_dir():
        target = f"{stem.lower()}.toml"
        for candidate in folder.iterdir():
            if candidate.name.lower() == target:
                return candidate
    return None


def find_site_config(root: Path, script_folder: str, script_name: str) -> SiteConfig | None:
    """Loaded settings for this script, or None to use the legacy script.

    A settings file that exists but is invalid raises ConfigError: a broken file must be
    noticed, not silently replaced by the old script.
    """
    path = config_path(root, script_folder, script_name)
    if path is None:
        return None
    config = load_site_config(path, FOLDERS[script_folder], root=root)
    return config if config.enabled else None


def all_config_paths(root: Path) -> list[tuple[str, Path]]:
    """(pipeline, path) for every site settings file (templates in platforms/ excluded)."""
    out: list[tuple[str, Path]] = []
    for pipeline in sorted(set(FOLDERS.values())):
        folder = Path(root) / pipeline
        if folder.is_dir():
            out += [(pipeline, p) for p in sorted(folder.glob("*.toml"))]
    return out
