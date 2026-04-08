"""Filtering functions for DICOM directory selection."""

import logging
import os

import numpy as np
import pandas as pd
import pydicom

from .discovery import is_dicom_file

logger = logging.getLogger(__name__)


def filter_already_segmented(pat_id_folders, output_dir):
    """Remove patients that already have results in the output directory."""
    filtered = dict(pat_id_folders)

    for root, _, files in os.walk(output_dir):
        if "results.csv" in files:
            try:
                df = pd.read_csv(os.path.join(root, "results.csv"), usecols=["pat_id"])
                if not df.empty:
                    pat_id = str(df["pat_id"].iloc[0]).strip()
                    if pat_id in filtered:
                        del filtered[pat_id]
                        logger.debug("Skipping already segmented patient %s", pat_id)
            except Exception as e:
                logger.warning("Error reading results.csv in %s: %s", root, e)

    logger.info("After filtering already segmented: %d patients", len(filtered))
    return filtered


def filter_non_ct(pat_id_folders):
    """Remove directories that contain non-CT modality DICOM files."""
    filtered = {}

    for pid, dirs in pat_id_folders.items():
        valid_dirs = []
        for directory, study_date in dirs:
            try:
                with os.scandir(directory) as entries:
                    for entry in entries:
                        if entry.is_file() and is_dicom_file(entry.path):
                            ds = pydicom.dcmread(entry.path, stop_before_pixels=True)
                            if ds.Modality != "CT":
                                logger.debug("Non-CT modality in %s, skipping", directory)
                                break
                    else:
                        valid_dirs.append((directory, study_date))
            except Exception as e:
                logger.warning("Error processing %s: %s", directory, e)

        if valid_dirs:
            filtered[pid] = valid_dirs

    logger.info("After filtering non-CT: %d patients", len(filtered))
    return filtered


def get_orientation(ds):
    """Determine the image orientation (Axial/Coronal/Sagittal) from DICOM dataset."""
    iop = ds.get((0x0020, 0x0037), None)
    if iop is None:
        return None
    iop = [float(v) for v in iop]
    row = np.array(iop[:3])
    col = np.array(iop[3:])
    normal = np.cross(row, col)

    labels = {
        "Axial": np.array([0, 0, 1]),
        "Coronal": np.array([0, 1, 0]),
        "Sagittal": np.array([1, 0, 0]),
    }

    best_match = None
    best_dot = -1
    for label, ref in labels.items():
        dot = abs(np.dot(normal, ref))
        if dot > best_dot:
            best_dot = dot
            best_match = label

    return best_match


def filter_axial_only(pat_id_folders):
    """Keep only directories with axial orientation."""
    filtered = {}

    for pid, dirs in pat_id_folders.items():
        valid_dirs = []
        for directory, study_date in dirs:
            try:
                with os.scandir(directory) as entries:
                    dicom_file_paths = [
                        entry.path for entry in entries
                        if entry.is_file() and is_dicom_file(entry.path)
                    ]
            except FileNotFoundError:
                logger.warning("Directory not found: %s", directory)
                continue

            if not dicom_file_paths:
                continue

            # Use first valid file (deterministic, not random)
            try:
                ds = pydicom.dcmread(dicom_file_paths[0], stop_before_pixels=True)
                orientation = get_orientation(ds)
            except Exception as e:
                logger.warning("Failed to read DICOM %s: %s", dicom_file_paths[0], e)
                continue

            if orientation == "Axial":
                valid_dirs.append((directory, study_date))
            else:
                logger.debug("Non-axial (%s) directory %s, skipping", orientation, directory)

        if valid_dirs:
            filtered[pid] = valid_dirs

    logger.info("After filtering non-axial: %d patients", len(filtered))
    return filtered


def keep_most_slices(pat_id_folders):
    """For each patient, keep only the directory with the most files."""
    filtered = {}

    for pid, dirs in pat_id_folders.items():
        max_files = 0
        best_dir = None

        for directory, study_date in dirs:
            file_count = sum(len(files) for _, _, files in os.walk(directory))
            if file_count > max_files:
                max_files = file_count
                best_dir = (directory, study_date)

        if best_dir:
            filtered[pid] = [best_dir]

    logger.info("After keeping most slices: %d patients", len(filtered))
    return filtered
