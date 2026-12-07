"""XD8: Titan-size proof spec for Klawf = XD2's a-step (za-mh-75 + pc6gc, VX shared build + the four XD candidate
layers) with titan-scale-03 installed LAST: its 71 files go into the test overlay (above the candidate group and
the pin). Before writing them the overlay re-runs XD8_titan_scale3.check against the group this run actually
mounted (<data>/mods/candidates) + the pin, and refuses if any input table/cfg changed since the layer was built.
usage: XD8_klawf.py specs | run <plan.json> | check <plan.json>"""
import json

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD2_klawf as XD2  # noqa: E402  (patches XD_klawf.overlay/env_of for mh-75 + pc6gc)

XD = XD2.XD
LABEL = 'xd-klawf-t01'
LAYER = Path('D:/Games/Paldea/pc-agent-20261114/private/xd/titan-scale-03')
_overlay = XD.overlay


def overlay(value, overlay_romfs):
    value = dict(value)
    name = value.pop('titan_scale')
    import XD8_titan_scale3 as T3
    layer = LAYER.parent / name
    rec = json.loads((Path(overlay_romfs).parents[3] / 'vp-shared.json').read_text(encoding='utf-8'))
    group = Path(rec['candidates']['entry'])                       # the group this run mounted (VP_shared.attach)
    bad = T3.check(layer, group)
    XD.require(not bad, f'XD8: {name} inputs changed since build (rebuild per XD8_rebuild_order.md): {sorted(bad)}')
    state = _overlay(value, overlay_romfs)
    src = layer / 'romfs'
    files = [p for p in src.rglob('*') if p.is_file()]
    for p in files:
        t = Path(overlay_romfs) / p.relative_to(src)
        XD.require(not t.exists(), f'XD8: two overlay writers for {t}')
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, t)
    return dict(state, titan_scale=name, titan_files=len(files), titan_group=group.name)


XD.overlay = overlay                 # run_unified_za_qa imports the layer module XD_klawf by name


def plan():
    p = dict(XD2.plans()['a01'], label=LABEL)
    p[XD.KEY] = dict(p[XD.KEY], titan_scale=LAYER.name)
    p['capture_frames'] = [3400, 4200, 8800, 9300, 9400, 9550, 9750, 10000, 10300, 10700]
    return p


SEE = ('xd-klawf-t01 (Titan size proof). Frames: 3400/4200 player at the Stony Cliff arrival, Klawf up-slope; '
       '8800/9300/9400 camera on Klawf: PASS = Klawf on the cliff about 5x a normal Klawf (body ~12 m wide, ~5 m tall, '
       'several times the player\'s height), standing on ground, not clipped into rock; 9550-10700 PASS = lock-on '
       'reticle on Klawf, Rogue boss HP bar, moves land; fight starts within ~2 s of the lock (no white-screen/arena '
       'wait). FAIL = normal-size or alpha-size (~1.65x) Klawf, white or black screen after the fight trigger, or a '
       'layer refusal in the log. Log: overlay state titan_scale=titan-scale-03 titan_files=71. Phase 2 is the same '
       'size in SV (5x/5x); it is seen in the b-step (b05 + this layer), not reachable in this spec.')


def write_specs():
    p = plan()
    XD.require(not (XD.QA / LABEL).exists() and not (XD.PRIVATE / 'runs' / LABEL).exists(), 'label in use')
    pp = HERE / f'XD8_{LABEL}.json'
    pp.write_text(json.dumps(p, indent=1), encoding='utf-8')
    s = HERE / f'XD8_{LABEL}-spec.json'
    s.write_text(json.dumps({
        'label': LABEL, 'cwd': HERE.as_posix(), 'timeout_seconds': 900,
        'purpose': f'XD Klawf Titan size proof on {XD2.HOST} + {XD2.MEM}, VX shared build + candidate_layers '
                   f'{p["candidate_layers"]} + XD overlay (arrival, event, pc6gc, then {LAYER.name} last, '
                   f'input-hash checked). Hidden, muted, private save copy. ' + SEE,
        'command': [XD.PY, '-B', Path(__file__).as_posix(), 'run', pp.as_posix()],
        'env': {'PYTHONIOENCODING': 'utf-8', 'SR_FAST_STAGE': '1', 'FT_BC': 'on', 'W4T_IDX': 'keep',
                'VP_TEST_HOST': XD2.HOST, 'LARECOMP_APP_MEMORY_MB': XD2.MEM_MB},
    }, indent=1), encoding='utf-8')
    return s


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'specs':
        print(write_specs())
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    elif cmd == 'run':
        raise SystemExit(XD.run(sys.argv[2]))
