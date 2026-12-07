"""W24 v3 runner: run_unified_za_qa with W24_layer3 (stage paldea-w24-sv-npcs-v3-01, W24_stage3).

  W24_run3.py <control.json>               run (lead slot only: hidden, muted, private save copy)
  W24_run3.py <control.json> --dry-check   static: stage SHAs, root patch in memory, travel tables
  W24_run3.py --specs                      (re)write W24_w24-nemona-v3-a01{,-spec}.json
Pass criteria: W24_sv_npcs.md, "v3 in-game check".
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
LABEL = 'w24-nemona-v3-a01'
STOP = 15780            # recent runs froze near f16017
PURPOSE = (
    'W24b v3 SV NPCs in game. Stage paldea-w24-sv-npcs-v3-01 (W24_stage3) = W6C -05 + v3 Nemona (4003: hair spring '
    'chains, joint eye look-at, retimed ballthrow01) 4 units north of the Poco-arrival Youngster drawn as SV Youngster '
    'race02 (4339); Youngster race03 (4340) and Student race01 (4485) moved 4+ units from the arrival so three skin '
    'tones share the frame. Arrive 1 unit +x of Nemona, talk (4 taps x 2 A), W6C battle script (send-out throw), win, '
    'second talk (hair swing on her turn), then a short walk + camera yaw (eye look-at follows the player). Stop 15780 '
    '(freeze near f16017). Pass criteria: W24_sv_npcs.md "v3 in-game check". Eye fallback = v2 .tralk.')


def control():
    import W6C_run as R
    import W24_stage3 as S
    m = json.loads((S.OVERLAY / 'overlay-manifest.json').read_text())
    c = R.control_close(LABEL, m['npc_positions']['npc_pld_w6_nemona'])
    ing = c.pop('w6c_ingredient')
    ing.pop('w6c')
    ing['w24'] = S.STAGE
    c['w24_ingredient'] = ing
    T0 = R.T0
    t2 = T0 + 5560                                                  # 14760: second talk (after the win text)
    keys = [R.BOOT, *R.talk_close(T0), *(f'{t}:A:10' for t in range(T0 + 520, T0 + 1100, 60)),
            *R.fight(T0 + 1200, T0 + 4600),
            *(f'{t}:A:10' for t in range(T0 + 4700, T0 + 5500, 80)),
            *R.talk_close(t2),                                      # 14760-15180: Nemona turns again (hair)
            f'{t2 + 460}:B:8',                                      # 15220: close any open line
            f'{t2 + 500}:STICK_DOWN:40', f'{t2 + 620}:STICK_RIGHT:40',   # 15260 / 15380: walk past her (eyes)
            f'{t2 + 740}:STICK_UP:40', f'{t2 + 860}:RSTICK_RIGHT:60']    # 15500 walk back, 15620 camera yaw
    caps = [4220, 8900, T0 + 50, T0 + 170, T0 + 290, T0 + 410,     # arrival idle, four talk taps (turn + hair)
            T0 + 700, T0 + 1100, T0 + 1220, T0 + 1800, T0 + 3400,  # VS text, send-out throw, fight
            T0 + 4800,                                              # win
            t2 + 50, t2 + 290, t2 + 420,                            # second talk: turn, hair settle
            t2 + 570, t2 + 690, t2 + 930]                           # walking: look-at, hair on the walk + yaw
    assert len(caps) <= 18 and caps == sorted(set(caps)) and max(caps) < STOP <= 15800
    assert max(int(k.split(':')[0]) for k in ','.join(keys).split(',')) < STOP
    c.update(stop_frame=STOP, capture_frames=caps, input=','.join(keys))
    return c


def specs():
    c = control()
    plan, spec = HERE / f'W24_{LABEL}.json', HERE / f'W24_{LABEL}-spec.json'
    for p in (plan, spec):
        if p.exists():
            raise FileExistsError(f'{p.name} exists (specs are new files, never rewritten in place)')
    plan.write_text(json.dumps(c, indent=2) + '\n')
    spec.write_text(json.dumps({'label': f'paldea-unified-za-{LABEL}', 'purpose': PURPOSE, 'cwd': HERE.as_posix(),
                                'timeout_seconds': 2400,
                                'command': [PY, '-B', (HERE / 'W24_run3.py').as_posix(), plan.as_posix()],
                                'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=2) + '\n')
    return spec


if __name__ == '__main__':
    if sys.argv[1:] == ['--specs']:
        print(specs())
        raise SystemExit(0)
    path = Path(sys.argv[1])
    value = json.loads(path.read_bytes())
    if len(sys.argv) > 2 and sys.argv[2] == '--dry-check':
        import W24_layer3
        print(W24_layer3.dry_check(value['w24_ingredient']))
        raise SystemExit(0)
    import run_unified_za_qa as qa
    qa.LAYERS['w24_ingredient'] = 'W24_layer3'
    raise SystemExit(qa.main(path))
