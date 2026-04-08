"""Volume calculation from a segmentation mask."""

import numpy as np
import SimpleITK as sitk


def calculate_mask_volume(ct_path, mask_path, in_cm3=False):
    """Calculate the volume of non-zero voxels in a mask.

    Returns volume in mm^3 (default) or cm^3 if in_cm3=True.
    """
    ct_image = sitk.ReadImage(str(ct_path))
    mask_image = sitk.ReadImage(str(mask_path))
    spacing = ct_image.GetSpacing()
    mask_array = sitk.GetArrayFromImage(mask_image)

    voxel_volume = spacing[0] * spacing[1] * spacing[2]
    voxel_count = np.sum(mask_array > 0)
    total_volume = voxel_count * voxel_volume

    return total_volume / 1000 if in_cm3 else total_volume
