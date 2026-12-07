"""W24e: v3 test stage rebuilt with the springs-gated converter revision (W24_convert3 REV 02, packs in chars3s).

Same cast, placements and W6C -05 data as W24_stage3 / stage-v3-01. Only the converter revision and the stage name
change: stage paldea-w24-sv-npcs-v3s-01 -> private/w24/stage-v3s-01 (mod w24-sv-npcs-v3, as v3-01, so W24_layer3
mounts it unchanged once the W24_stage3 constants point here).

  W24_v3s.py --stage | --check | --springs     static (springs = W24_springcheck on every staged .trssp)
  W24_v3s.py --specs                           write W24_w24-nemona-v3s-a01{,-spec}.json (new files only)
  W24_v3s.py <plan.json> [--dry-check]         run (lead slot only) / static dry check
Static parts need no game, lock or compiler.
"""
import json
import os
import sys
from pathlib import Path

os.environ['W24_C3_REV'] = '02'                 # before W24_convert3 is imported (W24_stage3 imports it)
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_stage3 as S  # noqa: E402

if S.C3.REV != '02':
    raise RuntimeError('W24_convert3 was imported before W24_C3_REV=02 was set')
S.STAGE = 'paldea-w24-sv-npcs-v3s-01'
S.OUT = S.C3.X.W24 / 'stage-v3s-01'
S.OVERLAY = S.OUT / 'overlay'
S.ROMFS = S.OVERLAY / 'mods' / S.MOD / 'romfs'

OLD = 'w24-nemona-v3-a01'
LABEL = 'w24-nemona-v3s-a01'
STOP = 15780
PURPOSE = (
    'W24e v3 SV NPCs with springs gated to Z-A stock limits (W24_convert3 REV 02, W24_springcheck). Stage '
    'paldea-w24-sv-npcs-v3s-01 = stage-v3-01 cast and route (Nemona 4003, Youngster race02/03 4339/4340, Student '
    'race01 4485). Validity: romfs-reads.log must show the mod placement_npc_spawner_transform_array.bin and the four '
    'tr4xxx trsot reads; without them the NPCs never spawned and the run says nothing about W24 (as '
    'w24-nemona-v3-no-springs). Then: does the field appear after f8900 (a01 stalled after the tr4145 LOD buffers, '
    'before tr4485_00.trmtr), hair swing, skin tones, eyes, throw. Pass criteria: W24_sv_npcs.md "v3 in-game check" '
    'and "v3 springs fix".')


def specs():
    plan, spec = HERE / f'W24_{LABEL}.json', HERE / f'W24_{LABEL}-spec.json'
    for p in (plan, spec):
        if p.exists():
            raise FileExistsError(f'{p.name} exists (specs are new files, never rewritten in place)')
    c = json.loads((HERE / f'W24_{OLD}.json').read_bytes())
    c['label'] = LABEL
    c['w24_ingredient']['w24'] = S.STAGE
    caps = c['capture_frames']
    assert c['stop_frame'] == STOP and len(caps) <= 18 and max(caps) < STOP <= 15800
    plan.write_text(json.dumps(c, indent=2) + '\n')
    s = json.loads((HERE / f'W24_{OLD}-spec.json').read_bytes())
    s.update(label=f'paldea-unified-za-{LABEL}', purpose=PURPOSE)
    s['command'][2:] = [Path(__file__).resolve().as_posix(), plan.as_posix()]
    spec.write_text(json.dumps(s, indent=2) + '\n')
    return spec


def springs():
    import W24_springcheck as SC
    rows = SC.pack(S.ROMFS)
    return {'trssp': len(rows), 'failures': [r for r in rows if r['bad']]}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--stage']:
        m = S.stage()
        print(json.dumps({'stage': m['stage'], 'files': len(m['files']), 'linked': m['hardlinked_pack_files'],
                          'converter': m['converter']}))
    elif a == ['--check']:
        r = S.check()
        print(json.dumps({**r, 'mismatched': r['mismatched'][:5]}))
        raise SystemExit(1 if r['mismatched'] or not r['manifest_equal'] else 0)
    elif a == ['--springs']:
        r = springs()
        print(json.dumps(r)[:2000])
        raise SystemExit(1 if r['failures'] else 0)
    elif a == ['--specs']:
        print(specs())
    else:
        value = json.loads(Path(a[0]).read_bytes())
        if value['w24_ingredient'].get('w24') != S.STAGE:
            raise SystemExit(f'plan is not for {S.STAGE}')
        if a[1:] == ['--dry-check']:
            import W24_layer3
            print(W24_layer3.dry_check(value['w24_ingredient']))
            raise SystemExit(0)
        import run_unified_za_qa as qa
        qa.LAYERS['w24_ingredient'] = 'W24_layer3'
        raise SystemExit(qa.main(Path(a[0])))
