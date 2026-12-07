"""UE: Cortondo plaza stall check on za-mh-17 with fo-open-trace (JR_ct_run conventions; see JN_house_hang.md ## UE).

Mounts W4Town_towns' p1_wrlv layer unchanged. env UE_CT picks the change:
  ctl   nothing added: the current composed stage at the fk-ct plaza (fk-ct stalled 12-01 10:21 on the stock host,
        fk-ct-fo1r reached field 12-01 19:06 on za-mh-17), so this pins which one the current stage reproduces
  anim  + the UE stage (private/ue01/wrlv-anim, UE_wrlv_anim.py): 148 SV animation companions/clips for the 20
        graphs no layer supplies (objects_un_pl01, objects_un_pokemoncenter01, ...). Files are ADDED into the mod
        that holds each graph; an existing mounted file is never replaced (refuses instead).

  UE_ct_run.py <plan.json> --dry-check   static: checks the additions against a retained mounted tree, then MH17 --check
  UE_ct_run.py <plan.json>               lead slot only (MH17_run rules; plan carries fo_host)"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

MODES = ('ctl', 'anim')
STAGE = Path('D:/Games/Paldea/pc-agent-20261114/private/ue01/wrlv-anim')
SAMPLE = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/fk-ct-fo1r/data')


def mode():
    value = os.environ.get('UE_CT', '')
    if value not in MODES:
        raise ValueError(f'UE_CT must be one of {MODES}, got {value!r}')
    return value


def long_path(path):
    text = str(Path(path).resolve())
    return text if text.startswith('\\\\?\\') else '\\\\?\\' + text


def additions(data):
    """[(source, target)] for every UE file: target sits in the mounted mod that holds the graph's folder."""
    manifest = json.loads((STAGE / 'manifest.json').read_text())
    mods = sorted(Path(data).glob('mods/*/romfs'))
    out = []
    for row in manifest['files']:
        path = row['logical_path']
        homes = [m for m in mods if os.path.isdir(long_path(m / os.path.dirname(path)))]
        if not homes:
            raise ValueError(f'UE: no mounted mod holds {os.path.dirname(path)}')
        target = homes[0] / path
        if any(os.path.exists(long_path(m / path)) for m in mods):
            raise ValueError(f'UE: {path} already mounted; refusing to replace')
        out.append((STAGE / 'romfs' / path, target))
    return out


def mount(value, data):
    chosen = mode()
    from W4Town_towns import mount as base
    out = base(value, data)
    added = []
    if chosen == 'anim':
        for source, target in additions(data):
            with open(long_path(source), 'rb') as stream:
                body = stream.read()
            with open(long_path(target), 'xb') as stream:      # 'x': never overwrite or write through a link
                stream.write(body)
            added.append(str(target))
    return dict(out, ue_ct=chosen, ue_added=len(added))


def dry_check(plan):
    chosen = mode()
    report = {'ue_ct': chosen, 'sample': str(SAMPLE)}
    if chosen == 'anim':
        pairs = additions(SAMPLE)
        report['would_add'] = len(pairs)
        report['mods'] = sorted({p[1].parts[p[1].parts.index('mods') + 1] for p in pairs})
        report['longest_target'] = max(len(str(p[1])) for p in pairs)
    return report


def mh17():
    import JN_house_run
    M = JN_house_run.mh17()                           # pins the passing mh-17u proof, as JN/JR do
    M.LAYERS['w4_area_ingredient'] = M.LAYERS['w4_area_ingredient'] | {'UE_ct_run'}
    return M


def main(argv):
    path = Path(argv[0])
    plan = json.loads(path.read_bytes())
    if plan.get('fo_host', {}).get('layers') != {'w4_area_ingredient': 'UE_ct_run'}:
        raise SystemExit('UE plans run on za-mh-17: fo_host.layers must register UE_ct_run for w4_area_ingredient')
    if argv[1:] == ['--dry-check']:
        print(json.dumps(dry_check(plan)))
        return mh17().main(['--check', str(path)])
    if argv[1:]:
        raise SystemExit(__doc__)
    mode()
    return mh17().main([str(path)])


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
