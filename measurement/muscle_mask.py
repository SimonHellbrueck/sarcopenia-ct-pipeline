"""L3-centered tissue mask creation."""

import logging
from pathlib import Path

import nibabel as nib
import numpy as np

logger = logging.getLogger(__name__)


def calc_muscle_mask(working_dir, l3_nii, tissue_nii, config):
    """Create a tissue mask centered on L3, extending +/- l3_offset_mm.

    The mask is saved to working_dir / config.measurement.mask_name.
    """
    l3_data = l3_nii.get_fdata()
    tissue_data = tissue_nii.get_fdata()

    z_spacing_mm = tissue_nii.header.get_zooms()[2]
    slices_offset = int(round(config.measurement.l3_offset_mm / z_spacing_mm))

    logger.debug("Z spacing: %.2f mm, slice offset: %d", z_spacing_mm, slices_offset)

    # Find L3 center slice
    l3_indices = np.argwhere(l3_data)
    l3_center = int(np.median(l3_indices[:, 2]))

    # Find closest tissue slice to L3 center
    tissue_indices = np.argwhere(tissue_data)
    tissue_z = tissue_indices[:, 2]
    closest_z = tissue_z[np.argmin(np.abs(tissue_z - l3_center))]

    logger.debug("L3 center: %d, closest tissue slice: %d", l3_center, closest_z)

    # Define range
    z_start = max(closest_z - slices_offset, 0)
    z_end = min(closest_z + slices_offset + 1, l3_data.shape[2])

    # Create mask
    tissue_mask = np.zeros_like(tissue_data)
    tissue_mask[:, :, z_start:z_end] = tissue_data[:, :, z_start:z_end]

    # Threshold: keep only voxels with value ~1
    subregion = tissue_mask[:, :, z_start:z_end]
    subregion[~np.isclose(subregion, 1, atol=1e-6)] = 0
    tissue_mask[:, :, z_start:z_end] = subregion

    # Save
    mask_path = Path(working_dir) / config.measurement.mask_name
    new_img = nib.Nifti1Image(tissue_mask, affine=tissue_nii.affine)
    nib.save(new_img, str(mask_path))

    logger.info("Muscle mask saved: %s (slices %d-%d)", mask_path, z_start, z_end)
