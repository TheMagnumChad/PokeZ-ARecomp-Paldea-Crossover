"""KR: write the TR-KE trace plans and slot specs for the egg module on za-mh-24 (static; no game).

  kr-egg-cap-01    AV Lumiose route on lumiose-open-01 (retained Wild Zone catch + menu/Boxes/Pokedex/manual Save):
                   the stock capture reaches the shared gift add 0x824fac through 0x824b84 -> 0x824ce8 with w1 = 3, so
                   one `[hj3] trace gift_add` line pins the PokemonParam shape and the method (TR-KE-1); the menu and
                   Boxes calls of the party reference give the 0x43f50 owners and counts (TR-KE-3).
  kr-egg-bench-01  the retained Station bench save route (supplied-station-aligned-save-01): `[hj3] trace bench`,
                   `bind` and the list `watch` lines pin the yes/no owner, the callback and the answer field (TR-KE-2).
No stock-gift-event route is known from a retained seed (see JP_eggs.md section KR); the capture is the same add.
usage: KR_egg_plans.py write | check
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
CWD = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work'
READY = Path('D:/Games/Paldea/temp/kr-ready.txt')
HOST = {'module': 'hj3-egg', 'env': {'LARECOMP_HJ_EGG': 'trace', 'LARECOMP_HJ_PICNIC': '1'}, 'log_prefix': '[hj3]'}


def route(name):
    if name == 'cap':
        base = json.loads((HERE / 'AV_regression_cases.json').read_text(encoding='utf-8-sig'))['play']
        return {'stop_frame': base['stop_frame'], 'capture_frames': base['capture_frames'], 'input': base['input'],
                'trace_reads': True, 'supplied_save_seed': base['supplied_save_seed']}
    base = json.loads((HERE / 'unified-za-station-bench-save-01.json').read_text(encoding='utf-8-sig'))
    return {'stop_frame': base['stop_frame'], 'capture_frames': base['capture_frames'], 'input': base['input'],
            'trace_reads': True, 'qa_save_seed': base['qa_save_seed'], 'render_at_1x': True}


PURPOSE = {
    'cap': 'TR-KE-1/3 on za-mh-24 (LARECOMP_HJ_EGG=trace + LARECOMP_HJ_PICNIC=1, observe-only): the retained AV Lumiose '
           'route with its Wild Zone catch. Pass: [hj3] installed 1 mode=trace hooks=8/8; one [hj3] trace gift_add line '
           'with w1=3 and the param/species/form/ball/rare fields; gift_add exit with manager_ready; [hj3] trace '
           'party_ref lines (owner, vtable, handle, count) and slot_get lines (one per slot reader: battle, send-out, heal, lists) for the menu/Boxes callers. Hidden, muted, private save copy.',
    'bench': 'TR-KE-2 on za-mh-24 (LARECOMP_HJ_EGG=trace + LARECOMP_HJ_PICNIC=1, observe-only): the retained Station '
             'bench save route. Pass: [hj3] installed 1 mode=trace hooks=8/8; [hj3] trace bench (owner, vtable, '
             'owner+8/+40), trace bind (list, owner, callback object) and trace watch lines (the list qword that '
             'changes when the answer is chosen). Hidden, muted, private save copy.'}


def build():
    ready = []
    for name in ('cap', 'bench'):
        label = f'kr-egg-{name}-01'
        plan = {'label': label, **route(name), 'hj3_host': HOST}
        spec = {'label': label, 'purpose': PURPOSE[name], 'cwd': CWD, 'timeout_seconds': 1800,
                'command': [PY, '-B', f'{CWD}/KR_run.py', f'{CWD}/KR_{label}.json'],
                'env': {'PYTHONIOENCODING': 'utf-8'}}
        (HERE / f'KR_{label}.json').write_text(json.dumps(plan, indent=2) + '\n', encoding='utf-8')
        (HERE / f'KR_{label}-spec.json').write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
        ready.append(str(HERE / f'KR_{label}-spec.json').replace('/', '\\'))
    READY.write_text('\n'.join(ready) + '\n', encoding='utf-8')
    print('\n'.join(ready))


if __name__ == '__main__':
    if sys.argv[1:] == ['write']:
        build()
    else:
        raise SystemExit(__doc__)
