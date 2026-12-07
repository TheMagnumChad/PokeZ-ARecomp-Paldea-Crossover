"""W24 lead runner: run_unified_za_qa with the W24 layer (converted SV Nemona + Youngster at the Poco arrival).

  W24_run.py <control.json>               run (lead slot only: hidden, muted, private save copy)
  W24_run.py <control.json> --dry-check   static: stage SHAs, root patch in memory, travel tables
  W24_run.py --specs                      (re)write W24_w24-nemona-a01{,-spec}.json
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
LABEL = 'w24-nemona-a01'
PURPOSE = (
    'W24: SV character models on Z-A NPC animation. Stage paldea-w24-sv-npcs-01 = W6C -05 (talk rows ahead of the '
    'stock trigger_global wildcard) + converted SV Nemona (template 2040, Lida tr0007 controller, re-baked clips) '
    '4 units north of the Poco-arrival Youngster, who is the converted SV Youngster (2360, Naveen tr0008 controller). '
    'Arrive 1 unit +x of Nemona, four facing taps each with two A presses (captures after each tap), then the W6C '
    'battle script (VS/court, fight, win) and a second talk (control: no 2nd battle). Stop 16200 (a whole-process '
    'freeze was seen at ~f16657). Read: f8900 both SV models standing (idle breathing, not T-pose, no white eyes); '
    'talk captures show Nemona turning to the player / talk pose; read log has tr2040_00/tr2360_00 model and '
    'motion reads. Talk dispatch itself is being debugged separately (yng1-a06 showed no talk), so a missing '
    'battle here is not a W24 verdict.')


def control():
    import W6C_run as R
    import W24_stage as S
    m = json.loads((S.OVERLAY / 'overlay-manifest.json').read_text())
    c = R.control_close(LABEL, m['npc_positions']['npc_pld_w6_nemona'])
    ing = c.pop('w6c_ingredient')
    ing.pop('w6c')
    ing['w24'] = S.STAGE
    c['w24_ingredient'] = ing
    assert len(c['capture_frames']) <= 18 and c['stop_frame'] <= 16200
    return c


def specs():
    c = control()
    plan, spec = HERE / f'W24_{LABEL}.json', HERE / f'W24_{LABEL}-spec.json'
    plan.write_text(json.dumps(c, indent=2) + '\n')
    spec.write_text(json.dumps({'label': f'paldea-unified-za-{LABEL}', 'purpose': PURPOSE, 'cwd': HERE.as_posix(),
                                'timeout_seconds': 2400,
                                'command': [PY, '-B', (HERE / 'W24_run.py').as_posix(), plan.as_posix()],
                                'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=2) + '\n')
    return spec


if __name__ == '__main__':
    if sys.argv[1:] == ['--specs']:
        print(specs())
        raise SystemExit(0)
    path = Path(sys.argv[1])
    value = json.loads(path.read_bytes())
    if len(sys.argv) > 2 and sys.argv[2] == '--dry-check':
        import W24_layer
        print(W24_layer.dry_check(value['w24_ingredient']))
        raise SystemExit(0)
    import run_unified_za_qa as qa
    qa.LAYERS['w24_ingredient'] = 'W24_layer'
    raise SystemExit(qa.main(path))
