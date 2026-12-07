"""XR: W12 slot-substitution fixes (supersedes XR_battleidle.py / xr-w12-battleidle-all-01) + the audit table.
za_portmon fills Z-A slots SV has no clip for from FALLBACK. Plainly wrong (judged vs what the slot is for in Z-A's
graph, XR_tracs decode of Pancham's .tracs):
  00012_battleidle02   (battle idle, idle_int 3, played while standing in battle) <- SV FIELD idle defaultidle02
                       -> SV battlewait01 (SV's own battle stance), else SV defaultwait01 (its stance when SV has no
                       battle-wait)
  0058x_fieldaction01_start/_end (overworld loop action 11) <- roar01 around a wait loop -> SV defaultidle01
Events: the slot's old .traef (cry PokeVoiceEvent, sounds, effect triggers timed to the old clip) is replaced by the
new source's own .traef, else by an empty one (24-byte zero-event table, as stock rest/sleep/stun loops).
Usage: XR_slots_all.py NAME [folder ...]  ; writes D:/Games/Paldea/temp/xr/slot-substitutions.tsv when no folders"""
import collections, hashlib, json, shutil, sys
from pathlib import Path

S = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
SV = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data')
ZA = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/za-root/ik_pokemon/data')
EMPTY = (ZA / 'pm0015/pm0015_00_00/pm0015_00_00_20271_rest01_loop.traef').read_bytes()
assert len(EMPTY) == 24
VERDICT = {   # (slot name, substituted SV clip name) -> verdict; anything not listed: 'ok: same family / calm'
    ('battleidle02', 'defaultidle02'): 'WRONG: field idle in a battle idle slot -> battlewait01/defaultwait01',
    ('fieldaction01_start', 'roar01'): 'WRONG: roar around a quiet overworld loop action -> defaultidle01',
    ('fieldaction01_end', 'roar01'): 'WRONG: roar around a quiet overworld loop action -> defaultidle01',
    ('backwalk01_loop', 'walk01_loop'): 'questionable: forward walk while backing up (no SV clip exists)',
    ('fieldaction01_loop', 'defaultwait01_loop'): 'ok: calm loop',
    ('battlewait01_loop', 'defaultwait01_loop'): 'ok: SV has no battle-wait; SV battles in defaultwait',
}
diff = json.load(open('D:/Games/Paldea/temp/XR-anim-diff.json'))


def subs(g):
    out = {}
    for x in diff.get(g, {}).get('other_sv_clip', []):
        if x.endswith('.tranm'):
            slot, src = (y[:-6] if y.endswith('.tranm') else y for y in x.split('<-'))
            out[slot] = src
    return out


def table():
    c = collections.Counter()
    for g in diff:
        for slot, src in subs(g).items():
            a, b = slot.split('_', 1)[1], src.split('_', 1)[1]
            if a != b:
                c[(a, b)] += 1
    rows = ['slot\tsubstituted SV clip\tports\tverdict']
    for (a, b), n in c.most_common():
        rows.append('%s\t%s\t%d\t%s' % (a, b, n, VERDICT.get((a, b), 'ok: same family / calm')))
    Path('D:/Games/Paldea/temp/xr/slot-substitutions.tsv').write_text('\n'.join(rows) + '\n')
    return len(rows) - 1


def put(out, man, mem, data):
    (out / 'romfs' / mem).parent.mkdir(parents=True, exist_ok=True)
    (out / 'romfs' / mem).write_bytes(data)
    man[mem] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def fix(g, out, man):
    d, sv = S / g[:6] / g, SV / g[:6] / g
    done = []
    plan = []
    s = subs(g)
    for slot, src in s.items():
        name = slot.split('_', 1)[1]
        if name == 'battleidle02' and src.endswith('defaultidle02'):
            new = next((c for c in ('00001_battlewait01_loop', '00000_defaultwait01_loop')
                        if (sv / ('%s_%s.tranm' % (g, c))).is_file()), None)
        elif name in ('fieldaction01_start', 'fieldaction01_end') and src.endswith('roar01'):
            new = '00010_defaultidle01' if (sv / ('%s_00010_defaultidle01.tranm' % g)).is_file() else None
        else:
            continue
        if new:
            plan.append((slot, new))
    for slot, new in plan:
        for ext in ('tranm', 'tracm', 'traef'):
            dst = d / ('%s_%s.%s' % (g, slot, ext))
            if not dst.is_file():
                continue                       # only replace kinds the slot has
            src = sv / ('%s_%s.%s' % (g, new, ext))
            data = src.read_bytes() if src.is_file() else (EMPTY if ext == 'traef' else None)
            if data is None:
                continue                       # no .tracm for the new clip: keep (material curves only)
            put(out, man, 'ik_pokemon/data/%s/%s/%s_%s.%s' % (g[:6], g, g, slot, ext), data)
        done.append('%s<-%s' % (slot, new))
    return done


if __name__ == '__main__':
    name, only = sys.argv[1], sys.argv[2:]
    out = Path('D:/Games/Paldea/pc-agent-20261114/private') / name
    assert not out.exists(), out
    man, res = {}, {}
    for g in sorted(diff):
        if only and g not in only:
            continue
        r = fix(g, out, man)
        if r:
            res[g] = r
    (out / (name + '.json')).write_text(json.dumps({'source': 'XR_slots_all.py (supersedes xr-w12-battleidle-all-01)',
                                                   'files': man}, indent=1))
    n = sum(len(v) for v in res.values())
    print(name, len(res), 'species,', n, 'slots,', len(man), 'files')
    if not only:
        print('table rows', table())
