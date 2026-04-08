"""Abdominal circumference measurement at L3 level."""

import logging
from pathlib import Path
from typing import Union

import cv2
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np

logger = logging.getLogger(__name__)

# Default CT windowing for soft-tissue abdomen
_WL, _WW = 40, 400
_V_MIN = _WL - _WW / 2
_V_MAX = _WL + _WW / 2


def waist_circumference(
    ct_src: Union[str, Path, nib.Nifti1Image],
    mask_src: Union[str, Path, nib.Nifti1Image],
    *,
    hu_threshold: int = -200,
    morph_kernel: int = 5,
    save_overlay: Union[str, Path, None] = None,
    rotate_overlay: int = 0,
) -> float:
    """Calculate abdominal circumference (cm) on the L3 mid-slice.

    Parameters
    ----------
    ct_src, mask_src : str | Path | nib.Nifti1Image
        The CT volume (HU) and binary L3 mask.
    hu_threshold : int
        HU cutoff separating body from air (default -200 HU).
    morph_kernel : int
        Square kernel size (px) for morphological closing.
    save_overlay : str | Path | None
        If given, write a PNG with the contour overlay.
    rotate_overlay : int
        0, 90, -90, or 180 degrees rotation for overlay.

    Returns
    -------
    float
        Waist circumference in centimetres.
    """
    if isinstance(ct_src, (str, Path)):
        ct_nii = nib.load(str(ct_src))
    else:
        ct_nii = ct_src

    if isinstance(mask_src, (str, Path)):
        mask_nii = nib.load(str(mask_src))
    else:
        mask_nii = mask_src

    if ct_nii.shape != mask_nii.shape:
        raise ValueError(f"Shape mismatch: CT {ct_nii.shape} vs mask {mask_nii.shape}")
    if not np.allclose(ct_nii.affine, mask_nii.affine):
        raise ValueError("CT and mask are not in the same physical space!")

    ct = ct_nii.get_fdata()
    mask = mask_nii.get_fdata().astype(bool)
    sx, sy = ct_nii.header.get_zooms()[:2]

    # Pick the slice at the median of the mask
    k = int(np.median(np.where(mask)[2]))
    slice_img = ct[:, :, k]

    # Segment outer body contour
    body = (slice_img > hu_threshold).astype(np.uint8)
    kern = np.ones((morph_kernel, morph_kernel), np.uint8)
    body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, kern)

    _, lbl, stats, _ = cv2.connectedComponentsWithStats(body)
    body = (lbl == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)

    contours, _ = cv2.findContours(body, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if len(contours) != 1:
        raise RuntimeError("Unexpected number of contours - check segmentation step.")
    cnt_px = contours[0][:, 0, :]

    # Physical length
    cnt_mm = np.column_stack([cnt_px[:, 0] * sx, cnt_px[:, 1] * sy])
    d = np.diff(cnt_mm, axis=0, append=cnt_mm[:1])
    waist_cm = np.linalg.norm(d, axis=1).sum() / 10.0

    # Overlay export
    if save_overlay is not None:
        _save_overlay(slice_img, cnt_px, save_overlay, rotate_overlay)

    return waist_cm


def _save_overlay(slice_img, cnt_px, save_path, rotate):
    """Save a contour overlay image."""
    h, w = slice_img.shape
    img_plot, cnt_plot = slice_img, cnt_px

    if rotate == 90:
        img_plot = np.rot90(slice_img, k=1)
        cnt_plot = np.c_[cnt_px[:, 1], w - 1 - cnt_px[:, 0]]
    elif rotate == -90:
        img_plot = np.rot90(slice_img, k=3)
        cnt_plot = np.c_[h - 1 - cnt_px[:, 1], cnt_px[:, 0]]
    elif rotate == 180:
        img_plot = np.rot90(slice_img, k=2)
        cnt_plot = np.c_[w - 1 - cnt_px[:, 0], h - 1 - cnt_px[:, 1]]

    dpi = 600
    fig = plt.figure(frameon=False)
    fig.set_size_inches(img_plot.shape[1] / dpi, img_plot.shape[0] / dpi)

    ax = plt.Axes(fig, [0, 0, 1, 1])
    ax.set_axis_off()
    fig.add_axes(ax)

    ax.imshow(img_plot, cmap="gray", origin="upper", vmin=_V_MIN, vmax=_V_MAX)
    ax.plot(cnt_plot[:, 0], cnt_plot[:, 1], linewidth=1)

    fig.savefig(str(save_path), dpi=dpi, bbox_inches="tight", pad_inches=0)
    plt.close(fig)
