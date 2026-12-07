"""XD2: the XD Klawf chain rebased to test host za-mh-75 + memory profile pc6gc (2026-12-04 lead switch).

Same plans, checks and candidate layers as XD_klawf.py (imported, not edited); differences only:
  - spec env VP_TEST_HOST=za-mh-75 (MH_module_run.test_host) and LARECOMP_APP_MEMORY_MB=6336;
  - the test overlay also gets pc6gc's trinity_config.trowc (private/vq-wh-pc, sha-pinned by vq-wh-pc.json);
  - fresh labels a03/b05/b06/c05/c06 (a02.. never ran).
usage: XD2_klawf.py specs | run <plan.json> | check <plan.json>
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD_klawf as XD  # noqa: E402

HOST, MEM_MB, MEM = 'za-mh-75', '6336', 'pc6gc'
WH = XD.PRIVATE / 'vq-wh-pc'
LABELS = {'a01': 'xd-klawf-a03', 'b01': 'xd-klawf-b05', 'b02': 'xd-klawf-b06', 'c01': 'xd-dash-c05', 'c02': 'xd-dash-c06'}
OLD = {'a01': 'xd-klawf-a02', 'b01': 'xd-klawf-b03', 'b02': 'xd-klawf-b04'}
_overlay, _env_of = XD.overlay, XD.env_of


def memory_files(name):
    meta = json.loads((WH / 'vq-wh-pc.json').read_text(encoding='utf-8'))
    out = {}
    for rel, row in meta['variants'][name].items():
        body = (WH / name / 'romfs' / rel).read_bytes()
        XD.require(sha256(body).hexdigest() == row['sha256'] and len(body) == row['bytes'], f'XD2: {name} {rel} changed')
        out[rel] = body
    return out


def overlay(value, overlay_romfs):
    value = dict(value)
    files = memory_files(value.pop('memory'))
    state = _overlay(value, overlay_romfs)
    for rel, body in files.items():
        t = Path(overlay_romfs) / rel
        XD.require(not t.exists(), f'XD2: two overlay writers for {rel}')
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
    return dict(state, memory=sorted(files))


def env_of(plan):
    return dict(_env_of(plan), LARECOMP_APP_MEMORY_MB=MEM_MB)


XD.overlay, XD.env_of = overlay, env_of          # run_unified_za_qa imports the layer module XD_klawf by name


def plans():
    out = {}
    for tag, p in XD.plans().items():
        p = dict(p, label=LABELS[tag])
        p[XD.KEY] = dict(p[XD.KEY], memory=MEM)
        out[tag] = p
    return out


def see(tag):
    s = XD.SEE[tag]
    for k, old in OLD.items():
        s = s.replace(old, LABELS[k])
    return s


def write_specs():
    paths = []
    for tag, plan in plans().items():
        XD.require(not (XD.QA / plan['label']).exists() and not (XD.PRIVATE / 'runs' / plan['label']).exists(),
                   f'label in use {plan["label"]}')
        p = HERE / f'XD2_{plan["label"]}.json'
        p.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        s = HERE / f'XD2_{plan["label"]}-spec.json'
        s.write_text(json.dumps({
            'label': plan['label'], 'cwd': HERE.as_posix(), 'timeout_seconds': 900,
            'purpose': f'XD Klawf chain step {tag} on {HOST} + {MEM} ({MEM_MB} MB), VX shared build + candidate_layers '
                       f'{plan["candidate_layers"]} + XD overlay {plan[XD.KEY]}. Hidden, muted, private save copy. '
                       + see(tag),
            'command': [XD.PY, '-B', Path(__file__).as_posix(), 'run', p.as_posix()],
            'env': {'PYTHONIOENCODING': 'utf-8', 'SR_FAST_STAGE': '1', 'FT_BC': 'on', 'W4T_IDX': 'keep',
                    'VP_TEST_HOST': HOST, 'LARECOMP_APP_MEMORY_MB': MEM_MB},
        }, indent=1), encoding='utf-8')
        paths.append(s.as_posix())
    (XD.TEMP / 'xd-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')
    (XD.TEMP / 'xd-specs-notes.txt').write_text('\n'.join(f'{LABELS[t]}: {see(t)}' for t in LABELS) + '\n',
                                                encoding='utf-8')
    return XD.TEMP / 'xd-specs.txt'


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'specs':
        assert memory_files(MEM) and all(p[XD.KEY]['memory'] == MEM for p in plans().values())
        print(write_specs())
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    elif cmd == 'run':
        raise SystemExit(XD.run(sys.argv[2]))
