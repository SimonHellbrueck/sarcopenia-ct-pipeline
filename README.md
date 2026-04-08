# Sarcopenia CT Analysis Pipeline

Automated CT-based body composition analysis pipeline for sarcopenia research. The pipeline discovers DICOM data, runs segmentation, and computes skeletal muscle measurements at the L3 vertebral level.

## Pipeline Stages

1. **DICOM Discovery** — Recursively finds DICOM directories and extracts patient IDs and study dates.
2. **Filtering** — Removes already-segmented patients, non-CT modalities, non-axial orientations, and selects the series with the most slices per patient.
3. **Segmentation** — Sends DICOM data to a BOA (Body and Organ Analysis) Docker container and runs TotalSegmentator for L3 vertebra identification.
4. **Measurement** — Creates an L3-centered tissue mask (±5 cm), then computes:
   - Skeletal muscle volume (mm³/cm³)
   - Skeletal muscle area at the L3 mid-slice (mm²)
   - Per-slice area data
   - Abdominal circumference at L3 (cm)
5. **Cleanup** — Removes intermediate files, keeping only results and key outputs.

## Prerequisites

- Python 3.9+
- [DCMTK](https://dicom.offis.de/dcmtk.php.en) (`storescu` binary)
- [BOA](https://github.com/UKA-IKT/boa) running as a Docker container
- CUDA-capable GPU (for TotalSegmentator)

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Copy `config.example.yaml` to `config.yaml` and adjust the paths:

```yaml
paths:
  dicom_input_dir: "/path/to/your/dicom/data"
  output_dir: "/path/to/output/segmentations"
  storescu_bin: "storescu"
  docker_compose_dir: "/path/to/boa/docker"
  overlay_collect_dir: "/path/to/collect/overlays"
```

See `config.example.yaml` for all available options.

## Usage

### Command Line

```bash
# Run the full pipeline
python -m sarcopenia_ct.cli --config config.yaml

# Dry run (list patients without processing)
python -m sarcopenia_ct.cli --config config.yaml --dry-run

# Process specific patients only
python -m sarcopenia_ct.cli --config config.yaml --patients 12345,67890

# Verbose logging
python -m sarcopenia_ct.cli --config config.yaml -v
```

### Python API

```python
from sarcopenia_ct.config import load_config
from sarcopenia_ct.pipeline import run_pipeline

config = load_config("config.yaml")
run_pipeline(config)
```

## Output

For each patient, the pipeline produces:
- `results.csv` — Per-slice measurements including volume, area, and abdominal circumference
- `L3_centered_tissue_mask.nii.gz` — The L3-centered tissue mask
- `<patient_id>.png` — Abdominal circumference overlay image

## Project Structure

```
sarcopenia_ct/
├── config.py                  # Configuration loading
├── cli.py                     # Command-line interface
├── pipeline.py                # Main orchestration
├── errors.py                  # BOA error detection
├── dicom/
│   ├── discovery.py           # DICOM file/directory discovery
│   └── filtering.py           # Series selection filters
├── segmentation/
│   ├── boa.py                 # BOA Docker integration
│   └── totalseg.py            # TotalSegmentator wrapper
├── measurement/
│   ├── muscle_mask.py         # L3 tissue mask creation
│   ├── volume.py              # Volume calculation
│   ├── area.py                # Area calculation
│   └── circumference.py       # Abdominal circumference
└── io/
    ├── results.py             # Results CSV handling
    ├── cleanup.py             # Output directory cleanup
    └── overlay.py             # Overlay image management
```

## References

- Wasserthal J, et al. TotalSegmentator: robust segmentation of 104 anatomic structures in CT images. *Radiol Artif Intell.* 2023;e230024.
- Koitka S, et al. BOA, A CT-Based Body and Organ Analysis for Radiologists at the Point of Care. *Invest Radiol.* 2024;59:433–441.
- Isensee F, et al. nnU-Net: a self-configuring method for deep learning-based biomedical image segmentation. *Nat Methods.* 2021;18:203–211.

## Cite

This repository contains the code used in the paper:

If you use this code, please cite the paper above.
