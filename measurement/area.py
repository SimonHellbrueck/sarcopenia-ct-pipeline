"""Area calculations from segmentation masks."""

import nibabel as nib
import numpy as np
import SimpleITK as sitk


def calculate_middle_slice_area(mask_path):
    """Calculate the area of the middle non-zero slice in a mask.

    Returns area in mm^2.
    """
    img = nib.load(str(mask_path))
    data = img.get_fdata()
    pixel_area = np.prod(img.header.get_zooms()[:2])

    valid_slices = [z for z in range(data.shape[2]) if np.any(data[:, :, z] == 1)]
    if not valid_slices:
        return 0.0

    mid_z = valid_slices[len(valid_slices) // 2]
    mid_slice = data[:, :, mid_z]

    return np.sum(mid_slice == 1) * pixel_area


def calculate_slice_areas(ct_path, mask_path, in_cm2=False):
    """Calculate per-slice areas of non-zero voxels in a mask.

    Returns (indices, areas) where indices are the non-zero slice indices
    and areas are in mm^2 (default) or cm^2 if in_cm2=True.
    """
    ct_image = sitk.ReadImage(str(ct_path))
    mask_image = sitk.ReadImage(str(mask_path))
    spacing = ct_image.GetSpacing()
    mask_array = sitk.GetArrayFromImage(mask_image)

    pixel_area = spacing[0] * spacing[1]
    areas = np.sum(mask_array > 0, axis=(1, 2)) * pixel_area

    if in_cm2:
        areas = areas / 100

    indices = np.where(areas > 0)[0]
    return indices, areas[indices]
