"""VT17: check temp/vt/patches/W6C_build-prebattle-tf21plus.patch (applied on top of the gap patch) without a build.

Loads a PATCHED COPY of W6C_build.py (default D:/Games/Paldea/temp/vt/vt17/b/.pc-work, or the live file once applied)
and calls build_map_talk on one probe talk-battle row (cloned from the old -tf22 W6T trigger, key renamed, call
stripped) appended to that trigger, once per W6_TALK mode. Expected:
  tf21, tf22, tf23 (any later mode)  -> the probe's command 23 is preceded by the call
  unset (tf4), tf6, tf7, tf20        -> no call; with W6_REQUIRE_PREBATTLE=1 -> ValueError (install refuses)

  VT17_prebattle_check.py [DIR_WITH_PATCHED_W6C_build.py]
"""
import copy
import importlib.util
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('D:/Games/Paldea/temp/vt/vt17/b/.pc-work')
TRIG = Path('D:/Games/Paldea/pc-agent-20261114/private/w6t-03-t1-f3-r2-tf22/overlay/mods/w6t-paldea-trainers/romfs/'
            'ik_event/bin/trigger/map/trigger_map_t2.bin')


def load():
    spec = importlib.util.spec_from_file_location('W6C_build_vt17', SRC / 'W6C_build.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    import W6C_trigger as T
    B = load()
    base = TRIG.read_bytes()
    donor = next(r for r in T.rows(base) if r['kind'] == 1 and any(
        c['code'] == 23 for b in r['branches'] for g in b['cmds'] for c in g))
    probe = copy.deepcopy(donor)
    probe['params'] = ['vt17_probe_npc']
    for b in probe['branches']:
        b['cmds'] = [B.strip_prebattle(g) for g in b['cmds']]
    ok = True
    for mode, want, strict in [('tf21', 1, False), ('tf22', 1, False), ('tf23', 1, False), (None, 0, False),
                               ('tf6', 0, False), ('tf7', 0, False), ('tf20', 0, False),
                               ('tf7', 'refuse', True), (None, 'refuse', True), ('tf22', 1, True)]:
        env = {k: os.environ.pop(k, None) for k in ('W6_TALK', 'W6_REQUIRE_PREBATTLE')}
        if mode:
            os.environ['W6_TALK'] = mode
        if strict:
            os.environ['W6_REQUIRE_PREBATTLE'] = '1'
        try:
            out = T.rows(B.build_map_talk([probe], base=base))
            row = next(r for r in out if r['params'] == ['vt17_probe_npc'])
            cmds = [c for b in row['branches'] for g in b['cmds'] for c in g]
            got = sum(1 for i, c in enumerate(cmds) if c['code'] == 23 and i and cmds[i - 1]['code'] == 22)
            got = 1 if got else 0
        except ValueError as e:
            got = 'refuse' if 'pre-battle call' in str(e) else f'error: {e}'
        finally:
            for k, v in env.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v
        res = 'OK' if got == want else 'FAIL'
        ok &= res == 'OK'
        print(f'{res}  W6_TALK={mode or "(unset=tf4)"} strict={int(strict)}  want={want} got={got}')
    print('ALL OK' if ok else 'FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
