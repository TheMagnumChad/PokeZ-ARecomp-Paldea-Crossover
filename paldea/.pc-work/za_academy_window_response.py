"""Measure the original window glow in one stationary three-opacity replay."""

from io import BytesIO

from PIL import Image
import numpy as np

from za_academy_lobby_hdr_review import alignment, crop
from za_native_station_profile_diff import MAX_FRAME_BYTES, bounded_bytes


CAMERA_SIZE = (1600, 900)
PANES = {'left_pane': (317, 141, 399, 321), 'right_pane': (730, 132, 824, 351)}
BRICK = (815, 77, 974, 205)


def verify_response(frames):
    pictures = []
    for path in frames:
        with Image.open(BytesIO(bounded_bytes(path, MAX_FRAME_BYTES)), formats=('PNG',)) as frame:
            if frame.width * 9 != frame.height * 16:
                raise ValueError('Expected Academy captures of the same widescreen camera')
            pictures.append(np.asarray(frame.convert('L').resize(CAMERA_SIZE, Image.Resampling.BILINEAR)))
    dark, half, bright = pictures
    edges = [alignment(dark, after, BRICK) for after in (half, bright)]
    wall_difference = [float(np.abs(crop(dark, BRICK).astype(np.int16) - crop(after, BRICK)).mean())
                       for after in (half, bright)]
    panes = {name: [float(crop(picture, box).mean()) for picture in pictures] for name, box in PANES.items()}
    aligned = all(exact >= .96 and exact >= shifted + .002 for exact, shifted in edges)
    localized = max(wall_difference) < .5
    increasing = all(half > low + .25 and high > half + .25 for low, half, high in panes.values())
    return {'wall_edge_alignment': edges, 'wall_mean_absolute_change': wall_difference, 'pane_mean_luma': panes,
            'camera_aligned': aligned, 'brick_control_stable': localized, 'pane_response_increasing': increasing,
            'controlled_endpoint_response_verified': aligned and localized and increasing, 'live_clock_coupled': False}
