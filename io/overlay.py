"""Overlay image management (rename by patient ID, collect to directory)."""

import logging
import os
import shutil
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def rename_overlay_by_patient(dirpath):
    """Rename abdominal_circumference.png to <patient_id>.png based on results.csv."""
    old_path = os.path.join(dirpath, "abdominal_circumference.png")
    csv_path = os.path.join(dirpath, "results.csv")

    if not os.path.exists(old_path):
        return
    if not os.path.exists(csv_path):
        return

    try:
        df = pd.read_csv(csv_path, usecols=["pat_id"])
        pat_id = str(df.loc[0, "pat_id"]).strip()
    except (KeyError, IndexError, pd.errors.EmptyDataError) as e:
        logger.warning("Could not read pat_id from %s: %s", csv_path, e)
        return

    if not pat_id:
        return

    new_path = os.path.join(dirpath, f"{pat_id}.png")
    if os.path.exists(new_path):
        logger.debug("Already renamed: %s", new_path)
        return

    os.rename(old_path, new_path)
    logger.debug("Renamed overlay: %s -> %s", old_path, new_path)


def collect_overlays(source_dirs, dest_dir):
    """Move all PNG files from source directories to a single destination."""
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)

    for dirpath in source_dirs:
        for img_path in Path(dirpath).glob("*.png"):
            target = dest / img_path.name
            if target.exists():
                logger.debug("Skipping existing: %s", target.name)
                continue
            shutil.move(str(img_path), str(target))
            logger.debug("Moved: %s -> %s", img_path, target)
