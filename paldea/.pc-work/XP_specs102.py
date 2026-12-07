"""XP round 32: HFR twins (not queued), base snap-b96d4acd4a (via vhn-92xbq).
  92xbh  92xbq (mh-79 defaults) + LARECOMP_HFR=120, tick-keyed input; mh-79 has no 60 fallback (XW_present is mh-80)
  92xoh  92xbh with the four mh-79 switches off (= the 92xo control)
  92xrh  92xbh + LARECOMP_SCALE=1.3333 (1440 lines; needs the SCALE allowlist key: request-vq-keys-2.md)
HFR arms drop VH_PROFILE (a present-frame window: at 120 it lands before the battle) and add FPS_INTERVAL=1, LOG_HITCH_MS=25,
LOG_PACE=1 (fps from the [hfr]/fps lines). Usage: XP_specs102.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
HFR = {'LARECOMP_HFR': '120', 'LARECOMP_INPUT_KEY': 'ticks', 'LARECOMP_FPS_INTERVAL': '1', 'LARECOMP_LOG_HITCH_MS': '25',
       'LARECOMP_LOG_PACE': '1', 'LARECOMP_QA_WALL_S': '2400', 'VH_PROFILE': None}
OFF = {'LARECOMP_VK_COMPUTE_COPY': '0', 'LARECOMP_VK_COMPUTE_MIRROR': '0', 'LARECOMP_VK_SET_WAYS': '1', 'LARECOMP_VK_PM_WAYS': '1'}
NOTE = ('Read fps from "[hfr] ~N fps" / fps-interval lines over the battle ticks; above 60 is possible (no fallback on mh-79). '
        'A wrong battle (banner stuck, move missed, menu desync) is a gameplay HFR bug, not a rendering fault: see XP_round32.md.')
for lab, env, why in (
        ('92xbh', HFR, 'mh-79 defaults at HFR 120. Forecast heavy 65-75 / light 95-110 fps; falsified < 62 (still paced at 60) or heavy > 90'),
        ('92xoh', {**HFR, **OFF}, 'mh-79 four switches off at HFR 120 (control for 92xbh). Forecast 92xbh minus 3-8 fps, same class'),
        ('92xrh', {**HFR, 'LARECOMP_SCALE': '1.3333'}, 'mh-79 defaults at HFR 120 and 1440 render lines. Forecast >= 92xbh (GPU part ~21% less), same class')):
    print(clone('92xbq', lab, f'XP {lab}: {why}. {NOTE} Host za-mh-79.', env=env))
