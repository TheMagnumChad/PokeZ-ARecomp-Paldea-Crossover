"""WJ r16: static check for WJ_gift_trace.c (TR-GP-1 / TR-TRADE-1). Usage: WJ_gift_trace.py check
Stock prologues of the five entries; 0x961964 / 0x9623d0 claimed by no MH manifest (exclusive); 0x656060 / 0x824fac /
0x825250 have only their known owners (chained through MH_hook_chain.c); the C entry table equals ENTRIES; off switch.
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SRC = HERE / 'WJ_gift_trace.c'
ENTRIES = {'gen': (0x656060, 'e80f19fcfd7b01a9fd430091fc6f02a9'), 'add': (0x824fac, 'fd7bbda9f50b00f9f44f02a9fd030091'),
           'room': (0x825250, 'ff4301d1fd7b02a9f51b00f9f44f04a9'), 'xctx': (0x961964, 'fd7bbea9f30b00f9fd030091e20301aa'),
           'xaward': (0x9623d0, '48bd02f008012691094141b908410091')}
SHARED = {0x656060: {'meal-power'}, 0x824fac: {'hj3-egg'}, 0x825250: {'tj-dragon-trial', 'tt-bbq'}}


def check():
    import W25T2_build as T
    T.image_checks(ENTRIES)
    text = SRC.read_text(encoding='utf-8')
    table = [int(x, 16) for x in re.findall(r'UINT64_C\((0x[0-9a-f]+)\),', text.split('wj_gt_entry')[1].split('};')[0])]
    if table != [a for a, _ in ENTRIES.values()]:
        raise ValueError(f'entry table {table}')
    if 'if (!mode || !*mode || !strcmp(mode, "0")) return;' not in text:
        raise ValueError('off switch missing')
    owners = {}
    for path in sorted(HERE.glob('MH*manifest.json')):
        for addr, who in json.loads(path.read_text(encoding='utf-8-sig')).get('entries', {}).items():
            if not addr.startswith("0x"):
                continue
            owners.setdefault(int(addr, 16), set()).update(who if isinstance(who, list) else [who])
    for a, _ in ENTRIES.values():
        if a in SHARED and not owners.get(a, set()) <= SHARED[a]:
            raise ValueError(f'{a:#x} owners {owners[a]}')
        if a not in SHARED and owners.get(a):
            raise ValueError(f'{a:#x} already claimed by {owners[a]}')
    return {'ok': True, 'entries': {k: hex(a) for k, (a, _) in ENTRIES.items()},
            'shared_owners': {hex(a): sorted(owners.get(a, ())) for a in SHARED}}


if __name__ == '__main__':
    print(json.dumps(check()))
