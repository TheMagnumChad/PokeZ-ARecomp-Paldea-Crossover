"""VT16: the cheapest end-to-end GYM LEADER proof on a pbc1 stage. Queue right after vt15-pbc-chain-02.

Katy (gym_mushi_leader_01) on the rebuilt W25 qa-open field stage (private/w25-pbc1/r/qa-open-field-tf22/stock):
talk (four facing taps), battle 3400 frames, re-talk, save. W25_run's own outcome check needs
CROSSOVER_W6T_DK_GYM_MUSHI_LEADER_01_WON + FSYS_YMAP_SCENARIO_GYM_CLEAR_MUSHI set in the saved game (win + badge)
and clear before. Source: rdq179 (rdq-paldea-unified-za-oo-s01, the first OO leader link), unchanged except
  label/qa_label -> vt16-katy-pb1, w25_sha256 / league_sha256 re-taken from the pbc1 stages, and no RD text wrapper
  (RD text needs chain-06; text is not what this proves). SV model stage w25-qaopen-field-tf22-oosvg is reused: it
  carries no trigger file (checked 2026-12-04, 3605 files, none *trigger*).
REFUSES unless the W6T, DK-01 and W25 qa-open stages are the pbc1 builds and Katy's talk row makes the call.

  VT16_gym_proof.py check   static: what it would run (refuses before chain-02)
  VT16_gym_proof.py run     writes temp/vt/vt16/vt16-katy-pb1.json and runs W25_run --run on it (slot only)
"""
import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SRC = Path('D:/Games/Paldea/temp/rd-qm3/rdq179.json')
OUT = Path('D:/Games/Paldea/temp/vt/vt16')
LABEL = 'vt16-katy-pb1'
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')


def control():
    import VT15_pbc_world as world
    world.activate()                                    # refuses if W6T -pbc1 is absent or wrong
    import VT15_pbc_chain as C
    import DK_league as dk
    stage = C.paths('w25-field-qaopen')[0]
    for need in (stage / 'manifest.json', dk.STAGES / 'stock' / 'manifest.json'):
        if not need.is_file():
            raise SystemExit(f'REFUSED: {need} not built (queue after vt15-pbc-chain-01/-02)')
    if not C.check('w25-field-qaopen'):                 # every kind-1 talk battle has the call; pins are pbc1
        raise SystemExit('REFUSED: VT15 check of w25-field-qaopen failed')
    if (QA / LABEL).exists():
        raise SystemExit(f'REFUSED: QA label {LABEL} already used')
    ctl = json.loads(SRC.read_text(encoding='utf-8'))
    base = ctl['w24_sv_ingredient']['base']
    if (base['w25_gate'], base['w25_layout'], ctl['w25_steps'][1]) != ('qa-open', 'field', ['battle', 3400]):
        raise SystemExit('REFUSED: rdq179 changed')
    ctl['label'] = base['qa_label'] = LABEL
    base['w25_sha256'] = sha256((stage / 'manifest.json').read_bytes()).hexdigest()
    base['league_sha256'] = sha256((dk.STAGES / 'stock' / 'manifest.json').read_bytes()).hexdigest()
    ctl['w25_purpose'] = ('VT16 gym-leader proof on pbc1 (Katy: talk -> battle HUD -> win flag + badge -> return, '
                          'save). ' + ctl['w25_purpose'])
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f'{LABEL}.json'
    p.write_text(json.dumps(ctl, indent=2) + '\n', encoding='utf-8')
    return p


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    if cmd not in (['check'], ['run']):
        raise SystemExit(__doc__)
    ctl = control()
    print('control', ctl)
    flags = ['--stock', '--tf22', '--doubles', 'skip', '--w12', '03b']
    sys.argv = [str(HERE / 'W25_run.py'), *flags, '--run', str(ctl)]
    if cmd == ['check']:                                # W25_run.dry_check reads w6t_ingredient, not the -sv wrapper
        import W25_run, DK_run
        base = json.loads(ctl.read_text(encoding='utf-8'))['w24_sv_ingredient']['base']
        W25_run.stage_for(base)
        DK_run.verify(base['league_profile'], base['league_sha256'])
        print('check OK: would run', sys.argv)
    else:
        runpy.run_path(str(HERE / 'W25_run.py'), run_name='__main__')
