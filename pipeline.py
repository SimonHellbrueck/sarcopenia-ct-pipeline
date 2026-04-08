"""Main pipeline orchestration."""

import logging
import time
from pathlib import Path

import nibabel as nib
import numpy as np

from .config import Config
from .dicom.discovery import find_dicom_dirs, group_by_patient
from .dicom.filtering import (
    filter_already_segmented,
    filter_axial_only,
    filter_non_ct,
    keep_most_slices,
)
from .errors import check_debug_output
from .io.cleanup import clean_dir
from .io.overlay import rename_overlay_by_patient
from .io.results import append_circumference, save_empty_results, save_slice_level_data
from .measurement.area import calculate_middle_slice_area, calculate_slice_areas
from .measurement.circumference import waist_circumference
from .measurement.muscle_mask import calc_muscle_mask
from .measurement.volume import calculate_mask_volume
from .segmentation.boa import send_dicom, wait_for_debug_output
from .segmentation.totalseg import run_totalsegmentator

logger = logging.getLogger(__name__)


def discover_and_filter(config: Config):
    """Run the DICOM discovery and filtering pipeline.

    Returns a list of (patient_id, study_date, directory) tuples.
    """
    logger.info("Discovering DICOM directories in %s", config.paths.dicom_input_dir)
    entries, _ = find_dicom_dirs(config.paths.dicom_input_dir)
    pat_id_folders = group_by_patient(entries)
    logger.info("Found %d patients", len(pat_id_folders))

    if config.paths.output_dir:
        pat_id_folders = filter_already_segmented(pat_id_folders, config.paths.output_dir)

    pat_id_folders = filter_non_ct(pat_id_folders)
    pat_id_folders = filter_axial_only(pat_id_folders)
    pat_id_folders = keep_most_slices(pat_id_folders)

    # Flatten to list
    flat = [
        (pid, study_date, directory)
        for pid, entries in pat_id_folders.items()
        for directory, study_date in entries
    ]
    logger.info("Pipeline will process %d patients", len(flat))
    return flat


def process_patient(pat_id, study_date, dicom_dir, dirpath, config):
    """Process a single patient: segmentation, measurement, circumference.

    Assumes BOA has already produced output in dirpath.
    """
    output = Path(dirpath)
    image_path = output / "image.nii.gz"
    l3_path = output / "vertebrae_L3.nii.gz"
    tissue_path = output / "tissues.nii.gz"
    mask_name = config.measurement.mask_name
    mask_path = output / mask_name

    # TotalSegmentator
    logger.info("Running TotalSegmentator for patient %s", pat_id)
    run_totalsegmentator(image_path, output, config)

    # Load masks
    l3_nii = nib.load(str(l3_path))
    tissue_nii = nib.load(str(tissue_path))
    l3_data = l3_nii.get_fdata()
    tissue_data = tissue_nii.get_fdata()

    if np.any(l3_data) and np.any(tissue_data):
        # Create muscle mask
        logger.info("Calculating muscle mask for patient %s", pat_id)
        calc_muscle_mask(dirpath, l3_nii, tissue_nii, config)

        # Volume
        volume = calculate_mask_volume(image_path, mask_path)

        # Area
        middle_area = calculate_middle_slice_area(mask_path)
        slice_indices, slice_areas = calculate_slice_areas(image_path, mask_path)

        # Save results
        save_slice_level_data(pat_id, volume, middle_area, slice_indices, slice_areas, dirpath)

        # Circumference
        try:
            overlay_path = None
            if config.circumference.save_overlay:
                overlay_path = output / "abdominal_circumference.png"

            waist_cm = waist_circumference(
                image_path,
                mask_path,
                hu_threshold=config.circumference.hu_threshold,
                morph_kernel=config.circumference.morph_kernel,
                save_overlay=overlay_path,
                rotate_overlay=config.circumference.rotate_overlay,
            )
            append_circumference(dirpath, waist_cm)
            logger.info("Patient %s: circumference = %.1f cm", pat_id, waist_cm)

            if overlay_path:
                rename_overlay_by_patient(dirpath)
        except Exception as e:
            logger.warning("Circumference failed for patient %s: %s", pat_id, e)
    else:
        logger.warning("Empty mask(s) for patient %s, saving empty results", pat_id)
        save_empty_results(pat_id, dirpath)

    # Cleanup
    clean_dir(dirpath, config.cleanup.keep_files)


def run_pipeline(config: Config, patient_filter=None):
    """Run the full sarcopenia CT analysis pipeline.

    Parameters
    ----------
    config : Config
        Pipeline configuration.
    patient_filter : set | None
        If given, only process patients whose IDs are in this set.
    """
    patients = discover_and_filter(config)

    if patient_filter:
        patients = [(pid, sd, d) for pid, sd, d in patients if pid in patient_filter]
        logger.info("Filtered to %d patients by ID", len(patients))

    i = 0
    while i < len(patients):
        pat_id, study_date, dicom_dir = patients[i]
        logger.info("Processing patient %s (%d/%d)", pat_id, i + 1, len(patients))

        # Send to BOA
        ref_time = time.time()
        send_dicom(dicom_dir, config)

        # Wait for BOA output
        debug_file, dirpath, _ = wait_for_debug_output(
            config.paths.output_dir, ref_time, config
        )

        if not debug_file:
            logger.warning("No output for patient %s, requeueing", pat_id)
            patients.append((pat_id, study_date, dicom_dir))
            i += 1
            continue

        # Check for errors
        error = check_debug_output(debug_file)
        if error == "cuda":
            logger.warning("CUDA error for patient %s, requeueing", pat_id)
            patients.append((pat_id, study_date, dicom_dir))
            i += 1
            continue
        if error in ("region", "size_mismatch"):
            save_empty_results(pat_id, dirpath)
            i += 1
            continue

        # Process
        try:
            process_patient(pat_id, study_date, dicom_dir, dirpath, config)
        except Exception as e:
            logger.error("Failed to process patient %s: %s", pat_id, e)

        i += 1

    logger.info("Pipeline complete. Processed %d patients.", len(patients))
