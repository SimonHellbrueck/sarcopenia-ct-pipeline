"""Output directory cleanup."""

import logging
import os
import shutil

logger = logging.getLogger(__name__)


def clean_dir(dir_path, keep_files):
    """Remove all files and subdirectories except those in keep_files."""
    keep = set(keep_files)

    for item in os.listdir(dir_path):
        if item not in keep:
            path = os.path.join(dir_path, item)
            if os.path.isfile(path) or os.path.islink(path):
                os.remove(path)
            elif os.path.isdir(path):
                shutil.rmtree(path)

    logger.debug("Cleaned %s, kept %s", dir_path, keep)
