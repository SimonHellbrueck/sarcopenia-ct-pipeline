"""Error detection from BOA debug output."""

import logging

logger = logging.getLogger(__name__)

CUDA_ERROR = "RuntimeError: Invalid device, must be cuda device"
REGION_ERROR = "ImageIO returns IO region that does not fully contain the requested region"
SIZE_MISMATCH = "does not match the required size"


def check_debug_output(debug_info_file):
    """Check a BOA debug_information.txt for known errors.

    Returns a string indicating the error type, or None if no error found.
    Possible return values: "cuda", "region", "size_mismatch", None
    """
    with open(debug_info_file) as f:
        content = f.read()

    if CUDA_ERROR in content:
        logger.warning("CUDA error detected in %s", debug_info_file)
        return "cuda"
    if REGION_ERROR in content:
        logger.warning("Region error detected in %s", debug_info_file)
        return "region"
    if SIZE_MISMATCH in content:
        logger.warning("Size mismatch detected in %s", debug_info_file)
        return "size_mismatch"

    return None
