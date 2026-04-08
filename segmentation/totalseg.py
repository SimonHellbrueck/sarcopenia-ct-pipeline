"""TotalSegmentator wrapper."""

import logging

from totalsegmentator.python_api import totalsegmentator

logger = logging.getLogger(__name__)


def run_totalsegmentator(input_path, output_dir, config):
    """Run TotalSegmentator on a NIfTI image."""
    logger.info("Running TotalSegmentator on %s", input_path)
    totalsegmentator(
        input=str(input_path),
        output=str(output_dir),
        task=config.segmentation.totalseg_task,
        fast=config.segmentation.totalseg_fast,
    )
