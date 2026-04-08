"""Configuration loading and defaults."""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import yaml

logger = logging.getLogger(__name__)


@dataclass
class PathsConfig:
    dicom_input_dir: str = ""
    output_dir: str = ""
    storescu_bin: str = "storescu"
    docker_compose_dir: str = ""
    overlay_collect_dir: str = ""


@dataclass
class BoaConfig:
    aet: str = "ORTHANC"
    host: str = "localhost"
    port: int = 4242


@dataclass
class SegmentationConfig:
    totalseg_task: str = "total"
    totalseg_fast: bool = False


@dataclass
class MeasurementConfig:
    mask_name: str = "L3_centered_tissue_mask.nii.gz"
    l3_offset_mm: int = 50


@dataclass
class CircumferenceConfig:
    hu_threshold: int = -200
    morph_kernel: int = 5
    rotate_overlay: int = -90
    save_overlay: bool = True


@dataclass
class PipelineConfig:
    sleep_interval_s: int = 30
    timeout_s: int = 1200


@dataclass
class CleanupConfig:
    keep_files: List[str] = field(default_factory=lambda: [
        "results.csv",
        "debug_information.txt",
        "L3_centered_tissue_mask.nii.gz",
        "vertebrae_L3.nii.gz",
        "tissues.nii.gz",
        "total-measurements.json",
        "image.nii.gz",
    ])


@dataclass
class Config:
    paths: PathsConfig = field(default_factory=PathsConfig)
    boa: BoaConfig = field(default_factory=BoaConfig)
    segmentation: SegmentationConfig = field(default_factory=SegmentationConfig)
    measurement: MeasurementConfig = field(default_factory=MeasurementConfig)
    circumference: CircumferenceConfig = field(default_factory=CircumferenceConfig)
    pipeline: PipelineConfig = field(default_factory=PipelineConfig)
    cleanup: CleanupConfig = field(default_factory=CleanupConfig)


def _merge(dataclass_obj, overrides: dict):
    """Merge a dict of overrides into a dataclass instance."""
    if not overrides:
        return
    for key, value in overrides.items():
        if hasattr(dataclass_obj, key):
            setattr(dataclass_obj, key, value)
        else:
            logger.warning("Unknown config key: %s", key)


def load_config(path: str) -> Config:
    """Load configuration from a YAML file, falling back to defaults."""
    cfg = Config()
    config_path = Path(path)
    if not config_path.exists():
        logger.warning("Config file not found: %s — using defaults", path)
        return cfg

    with open(config_path) as f:
        raw = yaml.safe_load(f) or {}

    _merge(cfg.paths, raw.get("paths"))
    _merge(cfg.boa, raw.get("boa"))
    _merge(cfg.segmentation, raw.get("segmentation"))
    _merge(cfg.measurement, raw.get("measurement"))
    _merge(cfg.circumference, raw.get("circumference"))
    _merge(cfg.pipeline, raw.get("pipeline"))
    _merge(cfg.cleanup, raw.get("cleanup"))

    return cfg
