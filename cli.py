"""Command-line interface for the sarcopenia CT pipeline."""

import argparse
import logging
import sys

from .config import load_config
from .pipeline import discover_and_filter, run_pipeline


def main():
    parser = argparse.ArgumentParser(
        description="Sarcopenia CT Analysis Pipeline",
    )
    parser.add_argument(
        "--config", "-c",
        required=True,
        help="Path to the YAML configuration file",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List patients that would be processed without running the pipeline",
    )
    parser.add_argument(
        "--patients",
        help="Comma-separated list of patient IDs to process (default: all)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug logging",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    config = load_config(args.config)

    patient_filter = None
    if args.patients:
        patient_filter = set(args.patients.split(","))

    if args.dry_run:
        patients = discover_and_filter(config)
        if patient_filter:
            patients = [(pid, sd, d) for pid, sd, d in patients if pid in patient_filter]
        print(f"Would process {len(patients)} patients:")
        for pid, study_date, directory in patients:
            print(f"  {pid}  {study_date}  {directory}")
        return

    run_pipeline(config, patient_filter=patient_filter)


if __name__ == "__main__":
    main()
