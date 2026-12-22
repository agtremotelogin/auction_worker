"""Lot images, like legacy `filterScripts.saveImageInFolder` + the legacy keyword master.

1. A script calls `saveImageInFolder(Img_URL, site, lot)`: the image is downloaded to
   `<image_dir>/raw/<site>_<lot>_<second>.jpg` and that name goes into the `imageName` column.
2. When the master inserts a new keyword lot, it returns its Lot_Id and the worker renames the
   image to `<image_dir>/processed/<Lot_Id>.jpg` (updated lots and All Data / Cloud keep theirs in raw/).

No pandas here: the master's tests import the ingest client, which uses this module.
"""

from __future__ import annotations

import contextlib
import logging
import os
import re
import shutil
import urllib.request
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

NO_IMAGE = "Not available"  # what legacy scripts store when there is no image
_IMAGE_DOWNLOAD_TIMEOUT_SEC = 30
_IMAGE_DIR: Path | None = None  # set by configure_images(); None = images are not downloaded


def configure_images(image_dir: Path) -> None:
    """Use `<image_dir>/raw` and `<image_dir>/processed` for lot images (legacy data/ folders)."""
    global _IMAGE_DIR
    for sub in ("raw", "processed"):
        (image_dir / sub).mkdir(parents=True, exist_ok=True)
    _IMAGE_DIR = image_dir


def saveImageInFolder(Img_URL: str, Site_Name: str, Lot_No: str) -> str:
    """Download a lot image to `raw/<site>_<lot>_<second>.jpg` and return its name, like legacy.

    Differences from legacy, for safety only: a download that fails (or a URL that is not
    http/https) returns "Not available" instead of raising, downloads time out after 30 s,
    and characters that are not allowed in file names are replaced with "_".
    """
    if _IMAGE_DIR is None:
        return NO_IMAGE
    url = str(Img_URL or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        return NO_IMAGE
    name = f"{Site_Name}_{Lot_No}_{datetime.now().second}"  # legacy naming
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name).strip()
    target = _IMAGE_DIR / "raw" / f"{name}.jpg"
    try:
        with urllib.request.urlopen(url, timeout=_IMAGE_DOWNLOAD_TIMEOUT_SEC) as resp, open(target, "wb") as f:
            shutil.copyfileobj(resp, f)
    except Exception as exc:  # noqa: BLE001 - a missing image must never stop the scrape
        logger.debug("Image download failed | url=%s error=%s", url, type(exc).__name__)
        with contextlib.suppress(OSError):
            target.unlink()
        return NO_IMAGE
    return name


def move_image_to_processed(image_name: str, lot_id: int) -> None:
    """Rename `raw/<image_name>.jpg` to `processed/<lot_id>.jpg` (legacy master did this on insert)."""
    if _IMAGE_DIR is None or not image_name:
        return
    with contextlib.suppress(OSError):  # legacy: `except: pass`
        os.replace(_IMAGE_DIR / "raw" / f"{image_name}.jpg", _IMAGE_DIR / "processed" / f"{lot_id}.jpg")
