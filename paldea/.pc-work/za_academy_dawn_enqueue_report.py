"""Separate an authenticated post-cleanup window sample from exact-rate calibration."""

from hashlib import sha256

import za_academy_dawn_enqueue_host as host
import za_academy_window_clock_frame_step as window


def observations(log):
    try:
        return host.observations(log)
    except ValueError as error:
        if str(error) != 'Both committed dawn packets must show natural progression and increasing opacity':
            raise

    # The first committed sample can prove a fresh draw independently of the interval after it.
    lines = log.splitlines()
    dawn = [line for line in lines if line.startswith(window.DAWN)]
    if len(dawn) != 2:
        raise ValueError('Expected both original dawn sample rows')
    rows = [window.adaptive.FRAME_ROW.fullmatch(line.removeprefix(window.DAWN)) for line in dawn]
    if not all(rows):
        raise ValueError('An original dawn sample row is incomplete')
    retained = '\n'.join(line for line in lines if line != dawn[1])
    result = host.observations(retained)
    result['dawn_pair_rate_calibration_withheld'] = {
        'original_marker_sha256': sha256('\n'.join(dawn).encode('ascii')).hexdigest(),
        'additional_frame': int(rows[1][1]), 'additional_native_time_ms': int(rows[1][2]),
        'additional_sample_age_ms': int(rows[1][3]), 'additional_elapsed_ms': int(rows[1][4]),
        'additional_opacity_q10': int(rows[1][5]),
    }
    return result
