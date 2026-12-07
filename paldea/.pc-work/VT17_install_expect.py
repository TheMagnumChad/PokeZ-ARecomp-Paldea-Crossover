"""VT17: what the install's trainer/gym/League outputs must hash to, so install and QA build the same bytes.

  VT17_install_expect.py emit              -> temp/vt/vt17/install-expect.json
      W6T: the expected pbc1 trigger sha per W6T stage (VT13 pbc-expect.json; known now, before any build).
      Every VT15 chain stage that exists: trigger file shas, manifest sha, battles/called. Run again after the chain.
  VT17_install_expect.py compare DIR [KEY] -> PASS/FAIL for an install output dir: every kind-1 talk battle in every
      trigger_map_t2.bin / production-trigger.bin has the call (the XW preflight rule: no_prebattle_call == 0) and,
      with KEY (a key of install-expect.json), the trigger shas equal the QA pbc1 stage's.
Manifests carry no absolute paths (checked for DK-01/02, W25 r, OZ), so a stage built with the same generator, flags
and inputs is byte-identical whatever folder it lands in; the trigger sha is the part the call changes, and it does
not depend on --doubles (skip and singles W6T stages share one expected trigger sha).
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path('D:/Games/Paldea/temp/vt/vt17/install-expect.json')
VT13 = Path('D:/Games/Paldea/temp/vt/vt13/pbc-expect.json')
TRIGS = ('trigger_map_t2.bin', 'production-trigger.bin')


def triggers(root):
    import VT15_pbc_chain as C
    return {k: p for k, p in C.walk(root).items() if k.rsplit('/', 1)[-1] in TRIGS}


def count(path):
    import VT15_pbc_chain as C
    return C.all_called(C.rows_of(path))


def emit():
    out = {f'w6t:{k}': dict(trigger_sha256=v['expected_trigger_sha256'], source='VT13 pbc-expect (static)')
           for k, v in json.loads(VT13.read_text(encoding='utf-8')).items() if 'expected_trigger_sha256' in v}
    import VT15_pbc_world as world
    try:
        world.activate()
    except SystemExit as e:
        print('chain stages not checked yet:', e)
    else:
        import VT15_pbc_chain as C
        for step in C.STEPS:
            root = C.paths(step)[0]
            if step == 'rd' or not root.exists():
                continue
            t = triggers(root)
            man = root / 'manifest.json'
            out[f'chain:{step}'] = dict(
                stage=str(root), manifest_sha256=sha256(man.read_bytes()).hexdigest() if man.is_file() else None,
                triggers={k: sha256(p.read_bytes()).hexdigest() for k, p in t.items()},
                battles_called={k: count(p) for k, p in t.items()})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(OUT, len(out), 'entries')


def compare(root, key=None):
    root = Path(root)
    t = triggers(root)
    ok = bool(t)
    for k, p in t.items():
        n, c = count(p)
        print(f'{"OK  " if n == c else "FAIL"} {k}: {n} talk battles, {c} with the call')
        ok &= n == c
    if key:
        want = json.loads(OUT.read_text(encoding='utf-8'))[key]
        if 'triggers' in want:
            got = {k: sha256(p.read_bytes()).hexdigest() for k, p in t.items()}
            same = got == want['triggers']
        else:
            got = [sha256(p.read_bytes()).hexdigest() for p in t.values()]
            same = got == [want['trigger_sha256']]
        print(('OK   ' if same else 'FAIL ') + f'trigger sha vs {key}')
        ok &= same
    print('PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['emit']:
        emit()
    elif a[:1] == ['compare'] and len(a) in (2, 3):
        raise SystemExit(compare(*a[1:]))
    else:
        raise SystemExit(__doc__)
