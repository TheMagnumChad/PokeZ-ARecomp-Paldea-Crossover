"""LH: write the two control JSONs and slot specs (static)."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
CWD = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work'

def route():
    edges = ['900:A:10', '2200:STICK_UP:100', '2500:A:10', '2840:STICK_UP:38', '3160:RSTICK_LEFT:15', '3340:ZL:520']
    # post-dawn lock cycles (dawn cutscene ~f3890-4450): ZL 260 of every 300; ordinary moves; one click per cycle
    for k in range(7):
        c = 4700 + 300 * k
        edges += [f'{c}:ZL:260', f'{c + 30}:Y:10', f'{c + 100}:X:10', f'{c + 170}:A:10', f'{c + 225}:RSTICK:6']
    return ','.join(edges)

CAPS = [3400, 3550, 3700, 3850] + [4700 + 150 * k for k in range(14)]
STOP = 6800
V = {
 'absol': dict(label='lh-abs-mega-02', layer=('lh_mega_ingredient', 'stock-absol-absolite'),
   purpose='TASK LH: stock Mega route by save seed. Private copy of stock-wild-target-01 with party slot 2 (the active partner) replaced by Absol Lv100 holding Absolite (677). Stock Wild Zone 1 route to the first ZL lock (f3340), baseline gauge captures before the dawn cutscene, then re-locks after dawn every 300 frames with one RSTICK (right-stick click = Mega) at +225 under ZL; captures every 150 frames. Pass: gauge full with lit R glyph, then visible Mega Absol after a click; see AS_w18_mega.md LH.'),
 'flygon': dict(label='lh-fly-mega-02', layer=('w18_custom_ingredient', 'six-custom-on-fletchling'),
   purpose='TASK LH: Mega Flygon by save seed on the W18 stack (needs AS_run_w18_mega.py --repin done and w18-flygon-stats). Same route and captures as lh-abs-mega-02 with party slot 2 = base Flygon Lv100 holding Flygonite (2686). Run only after the Absol spec shows how a stock Mega looks.'),
}
for name, v in V.items():
    cfg = {'label': v['label'], 'stop_frame': STOP, 'capture_frames': CAPS, 'input': route(), 'trace_reads': True,
           'qa_save_seed': 'stock-wild-target-01', 'lh_variant': name, v['layer'][0]: v['layer'][1],
           'render_at_1x': True, 'function_profile': {'frames': [4800, 6200], 'entries': ['70003aa940']}}
    (HERE / f'LH_{name}_mega_02.json').write_text(json.dumps(cfg, indent=1) + '\n', encoding='utf-8')
    spec = {'label': 'paldea-unified-za-' + v['label'], 'purpose': v['purpose'], 'cwd': CWD, 'timeout_seconds': 900,
            'command': [PY, '-B', f'{CWD}/LH_run.py', '--run', f'{CWD}/LH_{name}_mega_02.json']}
    (HERE / f'LH_{name}_mega_02_spec.json').write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
print(len(CAPS), STOP)
