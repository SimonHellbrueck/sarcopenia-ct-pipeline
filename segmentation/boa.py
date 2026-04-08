"""BOA (Body and Organ Analysis) Docker integration."""

import logging
import os
import subprocess
import time

logger = logging.getLogger(__name__)


def send_dicom(input_dir, config):
    """Send a DICOM directory to the BOA Docker container via storescu."""
    cmd = [
        config.paths.storescu_bin,
        "-v",
        "--scan-directories",
        "-aec", config.boa.aet,
        config.boa.host, str(config.boa.port),
        str(input_dir),
    ]
    logger.info("Sending DICOM to BOA: %s", input_dir)
    subprocess.run(cmd)


def wait_for_debug_output(output_dir, ref_time, config):
    """Poll for new debug_information.txt in the output directory.

    Returns (debug_info_path, dirpath, mtime) or (None, None, None) on timeout.
    """
    start_time = time.time()

    while True:
        for dirpath, _, filenames in os.walk(output_dir):
            if "debug_information.txt" in filenames:
                full_path = os.path.join(dirpath, "debug_information.txt")
                mtime = os.path.getmtime(full_path)
                if mtime > ref_time:
                    logger.info("Debug output detected: %s", full_path)
                    return full_path, dirpath, mtime

        if time.time() - start_time > config.pipeline.timeout_s:
            logger.warning("Timeout waiting for debug output. Restarting Docker.")
            restart_docker(config)
            time.sleep(config.pipeline.sleep_interval_s)
            return None, None, None

        time.sleep(config.pipeline.sleep_interval_s)


def restart_docker(config):
    """Restart the BOA Docker container via docker-compose."""
    project_dir = config.paths.docker_compose_dir
    logger.info("Restarting Docker in %s", project_dir)
    subprocess.run(["docker-compose", "down"], cwd=project_dir)
    subprocess.run(["docker-compose", "up", "-d"], cwd=project_dir)
