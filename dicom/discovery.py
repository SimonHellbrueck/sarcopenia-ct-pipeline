"""DICOM file and directory discovery."""

import logging
import os
from collections import defaultdict
from pathlib import Path

import pydicom

logger = logging.getLogger(__name__)


def is_dicom_file(path):
    """Check if a file is a valid DICOM by verifying the magic bytes at offset 128."""
    if os.path.basename(path).upper() == "DICOMDIR":
        return False
    try:
        with open(path, "rb") as f:
            f.seek(128)
            return f.read(4) == b"DICM"
    except Exception:
        return False


def find_dicom_dirs(start_dir):
    """Recursively find directories containing DICOM files.

    Returns a list of (patient_id, study_date, directory) tuples and a list
    of skipped directories.
    """
    result = []
    skipped_dirs = []

    for root, _, files in os.walk(start_dir):
        for file in files:
            fp = os.path.join(root, file)
            if is_dicom_file(fp):
                try:
                    ds = pydicom.dcmread(fp, stop_before_pixels=True)
                    patient_id = ds.PatientID
                    study_date_raw = ds.StudyDate
                    study_date = f"{study_date_raw[0:4]}-{study_date_raw[4:6]}-{study_date_raw[6:8]}"
                except Exception as e:
                    logger.warning("Failed to read DICOM %s: %s", fp, e)
                    patient_id = "Unknown"
                    study_date = "Unknown"
                result.append((patient_id, study_date, root))
                break
        else:
            skipped_dirs.append(root)

    logger.info("Found %d DICOM directories, skipped %d", len(result), len(skipped_dirs))
    return result, skipped_dirs


def group_by_patient(dicom_dirs_with_patient):
    """Group DICOM directories by patient ID.

    Returns a dict mapping patient_id -> list of (directory, study_date) tuples.
    """
    occurrences = defaultdict(list)
    for pid, study_date, directory in dicom_dirs_with_patient:
        occurrences[pid].append((directory, study_date))
    return dict(occurrences)
