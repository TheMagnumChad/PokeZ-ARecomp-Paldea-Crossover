"""W9 (2026-11-30): spec pairs for the arena bisect and the focused Wild Zone runs. Static: writes JSON only.

Arena bisect (seed absol-pre-01, the T1z-07 input, cut at f11500: only "arena or white" is asked):
  w9-absol-sp445-08    paldea-absol-sp445-qa     species only (Garchomp on stock Absol rows)
  w9-absol-cv359-08    paldea-absol-conv359-qa   T1 conversion with Absol's species put back
Focused Wild Zone 1 (seed stock-wild-target-01, the wz-fight-02 input unchanged; boss on 3 spawners + QA aid):
  w9-wz1-fight-01      paldea-wz1-fight-qa       lock-on, HP drop, half-HP shield
  w9-wz1-typeprb-01    paldea-wz1-typeprobe-qa   which type property parses (banner type names it)
  w9-wz1-titan-01      paldea-wz1-titan-qa       Dondozo alpha size next to the trainer, HP x4
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CWD = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work'
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'

ARENA_CAPTURES = [8200, 8500, 8800, 9100, 9500, 9800, 10120, 10500, 11000, 11470]
RUNS = [
    # (qa label, template plan, overlay, stop, captures, timeout, purpose)
    ('w9-absol-sp445-08', 'unified-za-w9-absol-t1z-07.json', 'paldea-absol-sp445-qa', 11500, ARENA_CAPTURES, 640,
     'Arena bisect A: stock Absol arena rows with ONLY the species set to Garchomp (devNo 445, formNo 0) + QA aid. '
     'Arena by f8500-10120 = species is fine; white = species-keyed hang'),
    ('w9-absol-cv359-08', 'unified-za-w9-absol-t1z-07.json', 'paldea-absol-conv359-qa', 11500, ARENA_CAPTURES, 640,
     'Arena bisect B: the full T1 conversion (moves, stats, drops, spawner tags) with ONLY the species put back '
     'to Absol 359/0 (as T1z) + QA aid. White = a converted field blocks the arena'),
    ('w9-wz1-fight-01', 'unified-za-w9-wz-fight-02.json', 'paldea-wz1-fight-qa', 10020, None, 721,
     'Focused WZ fight: converted Garchomp on the 3 Fletchling spawners only (not all 18), no trainer damage, '
     'boss atk/spAtk at QA power; lock-on HUD, HP drop, half-HP shield'),
    ('w9-wz1-typeprb-01', 'unified-za-w9-wz-fight-02.json', 'paldea-wz1-typeprobe-qa', 10020, None, 721,
     'Type property probe: one ChangePokemonType tag carrying PokeType/ChangeType/PokeChangeType/ExtendPokeType/'
     'PokeType1 each with a different type; the log banner type names the property that parses'),
    ('w9-wz1-titan-01', 'unified-za-w9-wz-fight-02.json', 'paldea-wz1-titan-qa', 10020, None, 721,
     'Focused Titan: alpha Dondozo (HP x4) on the 3 Fletchling spawners + QA aid; size next to the trainer, '
     'lock-on HP bar'),
]


def main():
    out = []
    for label, template, overlay, stop, captures, timeout, purpose in RUNS:
        plan = json.loads((HERE / template).read_text(encoding='utf-8'))
        plan['label'] = label
        plan['w9_boss_ingredient'] = overlay
        plan['stop_frame'] = stop
        if captures:
            plan['capture_frames'] = captures
        assert len(plan['capture_frames']) <= 18 and 30 <= plan['stop_frame'] <= 17200
        assert all(f < stop for f in plan['capture_frames'])
        assert len(label) <= 32 and timeout <= 3600
        plan_name = f'unified-za-{label[:-3]}-{label[-2:]}.json'
        spec_name = f'unified-za-{label[:-3]}-spec-{label[-2:]}.json'
        spec = {'label': f'paldea-unified-za-{label}', 'purpose': purpose, 'cwd': CWD, 'timeout_seconds': timeout,
                'command': [PY, '-B', f'{CWD}/run_lead_qa.py', f'{CWD}/{plan_name}']}
        (HERE / plan_name).write_text(json.dumps(plan, indent=2) + '\n', encoding='utf-8')
        (HERE / spec_name).write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
        out.append(spec_name)
    print('\n'.join(out))


if __name__ == '__main__':
    main()
