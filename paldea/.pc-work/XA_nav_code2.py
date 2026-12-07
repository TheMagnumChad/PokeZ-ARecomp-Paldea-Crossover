"""XA: second hop for XA_nav_code seeds called only through pointers (virtuals / task tables): 8-byte data pointers
to each seed function -> its vtable/table block -> code that ADRP+ADDs that block (constructors / registrars) ->
their callers; prints the strings each of those functions references. Read-only. python -I XA_nav_code2.py"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XA_nav_code as N  # noqa: E402

SEEDS = {'path requests task': 0x20d194, 'navigator update task': 0x20c684, 'update navigators task': 0x20d8e4,
         'UpdateNavigators a': 0x2ecac4c, 'UpdateNavigators b': 0x2ecae70, 'Navigator/Navmesh component factory': 0x10e95d4,
         'NavigatorSettings a': 0x2cdfbc, 'NavigatorSettings b': 0x2dd7c0, 'NavigatorSettings c': 0x45a82c,
         'NavmeshGroupActivator': 0x7400f0, 'WazaGimmickNavmeshSwitch a': 0xddea9c, 'WazaGimmickNavmeshSwitch b': 0x2af0fa0}


def main():
    import numpy as np
    img, callers, prolog, refs = N.load()
    data = np.frombuffer(img[N.TEXT_END:len(img) - (len(img) - N.TEXT_END) % 8], dtype='<u8')
    refs_by_func = {}
    for tgt, sites in refs.items():
        for s in sites:
            f = N.func_of(prolog, s)
            refs_by_func.setdefault(f, set()).add(tgt)
    out = {}
    for name, f in SEEDS.items():
        slots = (np.nonzero(data == f)[0] * 8 + N.TEXT_END).tolist()[:6]
        users = []
        for s in slots:
            a = s
            while a - 8 >= N.TEXT_END and 0x1000 <= int.from_bytes(img[a - 8:a], 'little') < N.TEXT_END:
                a -= 8                                     # walk to the start of the pointer block
            for t in (a, a - 16, a - 8):
                for site in refs.get(t, ()):
                    uf = N.func_of(prolog, site)
                    if uf is None:
                        continue
                    ctx = {'func': hex(uf), 'refs_block': hex(t), 'strings': N.strings_in(img, refs_by_func, uf)[:20],
                           'callers': []}
                    for c in callers.get(uf, ())[:8]:
                        cf = N.func_of(prolog, c)
                        ctx['callers'].append({'func': hex(cf), 'strings': N.strings_in(img, refs_by_func, cf)[:15]})
                    users.append(ctx)
        out[name] = {'pointer_slots': [hex(s) for s in slots], 'block_users': users[:6],
                     'own_strings': N.strings_in(img, refs_by_func, f)[:25]}
    Path('D:/Games/Paldea/temp/xa/nav-code2.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items():
        print(k, len(v['pointer_slots']), 'users', [u['func'] for u in v['block_users']], 'own', v['own_strings'][:6])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
