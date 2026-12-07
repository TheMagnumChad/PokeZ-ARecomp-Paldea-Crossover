"""VT3: w9/violet/decoded-compass = the w9/violet/decoded JSON files whose member Compass changes, re-decoded from
the Compass bytes (same layout, same {"values": [...]} shape). Readers that glob w9/violet/decoded (Q_raid_sites,
EG/S2/I) switch by path; members Compass leaves alone are not copied (read them from decoded/).
  python VT3_decoded_compass.py [--write]     default: dry (format self-check + changed-file list)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sv_source import compass, fixture_or_selected  # noqa: E402
from W4_area_import import resolve  # noqa: E402
from W9_flat import Schema  # noqa: E402

W9 = Path('D:/Games/Paldea/pc-agent-20261114/private/w9/violet')
SRC, DST = W9 / 'decoded', W9 / 'decoded-compass'


def plan():
    lay = compass(fixture_or_selected())
    members = {m[:-4] for m in lay.members() if m.endswith('.bin')}
    out = []
    for f in SRC.rglob('*_array.json'):
        rel = f.relative_to(SRC).as_posix().split('/', 1)[1][:-5]     # drop the pack folder, '.json'
        if rel not in members:
            continue
        bfbs = resolve([rel + '.bfbs'], seconds=120, limit=64 << 20)[rel + '.bfbs'][1]
        if bfbs is None:
            continue
        s = Schema(bfbs)
        old = json.loads(f.read_text(encoding='utf-8'))
        plain = resolve([rel + '.bin'], seconds=120, limit=64 << 20)[rel + '.bin'][1]
        same_shape = json.loads(json.dumps(s.decode(plain), default=str)) == old if plain else None
        out.append((f, json.loads(json.dumps(s.decode(lay.read(rel + '.bin')), default=str)), old, same_shape))
    return out


def main():
    rows = plan()
    for f, new, old, ok in rows:
        n = len(new.get('values', [])) if isinstance(new, dict) else '?'
        print(f'{f.relative_to(SRC).as_posix()[-70:]}: plain {len(old.get("values", []))} -> compass {n}; '
              f'format self-check {"ok" if ok else ok}')
    if '--write' in sys.argv:
        assert all(ok for *_, ok in rows), 'decode shape differs from decoded/; not writing'
        for f, new, *_ in rows:
            t = DST / f.relative_to(SRC)
            assert not t.exists(), t
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_text(json.dumps(new, indent=1), encoding='utf-8')
        print('wrote', len(rows), 'files under', DST)


if __name__ == '__main__':
    main()
