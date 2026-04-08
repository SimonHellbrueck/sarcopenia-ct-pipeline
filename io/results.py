"""Results saving."""

import os

import pandas as pd


def save_slice_level_data(pat_id, volume, middle_area, slice_indices, slice_areas, dirpath):
    """Save per-slice measurement data to results.csv."""
    n_slices = len(slice_indices)

    df = pd.DataFrame({
        "pat_id": [pat_id] * n_slices,
        "volume_mm3": [volume] * n_slices,
        "middle_slice_area_mm2": [middle_area] * n_slices,
        "slice_index": slice_indices,
        "slice_area_mm2": slice_areas,
    })

    csv_path = os.path.join(dirpath, "results.csv")
    df.to_csv(csv_path, index=False)


def save_empty_results(pat_id, dirpath):
    """Save empty/zero results for a patient that could not be processed."""
    save_slice_level_data(pat_id, 0, 0, [0], [0], dirpath)


def append_circumference(dirpath, waist_cm):
    """Append abdominal circumference to existing results.csv."""
    csv_path = os.path.join(dirpath, "results.csv")
    df = pd.read_csv(csv_path)
    df["abdominal_circumference_mm"] = waist_cm * 10
    df.to_csv(csv_path, index=False)
