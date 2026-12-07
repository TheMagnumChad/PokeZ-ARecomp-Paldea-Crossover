"""XP round 31: play-resolution court run (not queued). Twin of vhn-92xb (mh-79 defaults, FULL class, VK_PROF, lift 6336).
  92xr  za-mh-79 + LARECOMP_SCALE=1.3333: the game's targets at 1440 lines (2560x1440, the user's Match display) instead
        of the QA settings' resolution = 1.5x (1620 lines); the hidden window stays 960x540, so the window step (upscale /
        SMAA into the window) is the 540-line one. Needs LARECOMP_SCALE in the VH host-switch allowlist (a new frozen base).
Usage: XP_specs101.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
print(clone('92xb', '92xr', 'XP 92xr: play resolution - 92xb with the game rendered at 1440 lines (LARECOMP_SCALE=1.3333, '
            'output_scale.c test override) vs 92xb at 1.5x = 1620 lines. Forecast: battle median >= 92xb (about 21% fewer '
            'pixels for the game part; window step unchanged); falsified if median < 92xb - 2 or [dynres]/[vk] shows a render '
            'height other than 1440. Host za-mh-79.', env={'LARECOMP_SCALE': '1.3333'}))
