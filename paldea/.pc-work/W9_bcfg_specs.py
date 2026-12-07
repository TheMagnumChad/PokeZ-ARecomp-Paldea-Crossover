"""W9 (2026-11-30): -09 spec pairs for the arena white-screen fix (H-cfg, see W9_arena_bcfg.py). Writes JSON only.

All runs: seed absol-pre-01, the T1z-07 input (the run that reached the arena), trace_reads on, QA aid overlays.
Fix / H-cfg test (run whatever sp445-08 shows; they need nothing from it):
  w9-absol-sp445c-09  paldea-absol-sp445-bcfg-qa  sp445 + Garchomp _bousou cfg (single variable vs sp445-08)
  w9-absol-t1cfg-09   paldea-boss-swap-bcfg-qa    full T1 conversion + the cfg, full T1z-07 length
Only if H-cfg is refuted (sp445-08 or sp445c-09 reaches the arena AND cv359-08 / t1cfg-09 stays white):
  w9-absol-cvmove-09  paldea-absol-cvmove-qa      T1z base + converted moves only
  w9-absol-cvdrop-09  paldea-absol-cvdrop-qa      T1z base + converted drop table only (strengthen is the aid's)
  w9-absol-cvtags-09  paldea-absol-cvtags-qa      T1z base + converted spawner tags/knockback only
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CWD = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work'
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
TEMPLATE = 'unified-za-w9-absol-t1z-07.json'

ARENA_CAPTURES = [8200, 8500, 8800, 9100, 9500, 9800, 10120, 10500, 11000, 11470]
RUNS = [
    # (qa label, overlay, stop, captures (None = template's 18), timeout, purpose)
    ('w9-absol-sp445c-09', 'paldea-absol-sp445-bcfg-qa', 11500, ARENA_CAPTURES, 640,
     'H-cfg single variable: sp445 (stock Absol arena rows, devNo 445 formNo 0) + Garchomp '
     'pm0445_00_00_bousou.trpokecfg (copy of its plain cfg, as Absol ships). Arena = the missing per-species '
     'Rogue cfg caused the white screen'),
    ('w9-absol-t1cfg-09', 'paldea-boss-swap-bcfg-qa', 16700, None, 908,
     'Fix: full T1 conversion (converted Garchomp, formNo 0) + Garchomp _bousou cfg + QA aid. Expect the arena by '
     'f8500, the intro, a Garchomp fight (Outrage/Earthquake/Flamethrower/Rock Slide), Rogue title text'),
    ('w9-absol-cvmove-09', 'paldea-absol-cvmove-qa', 11500, ARENA_CAPTURES, 640,
     'Bisect if H-cfg is refuted: T1z base (Absol formNo 0) + converted moves 200/89/53/157 only. White = moves'),
    ('w9-absol-cvdrop-09', 'paldea-absol-cvdrop-qa', 11500, ARENA_CAPTURES, 640,
     'Bisect if H-cfg is refuted: T1z base + converted drop table (drop_item_table_oyabun_61 x6) only. White = drops'),
    ('w9-absol-cvtags-09', 'paldea-absol-cvtags-qa', 11500, ARENA_CAPTURES, 640,
     'Bisect if H-cfg is refuted: T1z base + converted spawner tags (DontGiveExp etc. dropped, knockback 1.5) '
     'only. White = spawner tags'),
]


def main():
    out = []
    template = json.loads((HERE / TEMPLATE).read_text(encoding='utf-8'))
    for label, overlay, stop, captures, timeout, purpose in RUNS:
        plan = dict(template)
        plan['label'] = label
        plan['w9_boss_ingredient'] = overlay
        plan['stop_frame'] = stop
        plan['trace_reads'] = True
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
