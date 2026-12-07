"""TD (2026-12-02): combined candidate release set chars3g-rel-03 = chars3g-full-02 + QJ gaze cap (8 deg) on EVERY pack
that has a .tralk (named + generic) + RZ face bake (chars3g-rz-01) for the 34 generic base packs.

  python TD_rel03.py build [--no-bake] [--only REGEX]   -> private/w24/chars3g-rel-03 (or chars3g-rel-03n with --no-bake)
  python TD_rel03.py verify [--no-bake]                 -> every pack: manifest hashes, tralk == limit(source tralk), changes only tralk
  python TD_rel03.py sample [--no-bake]                 -> converter check (full rebuild with env) on a few keys

Never edits full-02 / rz-01: files are hard-linked (no D: growth) and only the tralk (and pack-manifest.json) are new files.
chars3g-rel-03n is the switch-off for the RZ bake (QJ only). W21 default stays full-02 until the lead switches it.
"""
import hashlib, json, os, re, sys
from pathlib import Path

os.environ.setdefault('W24_C3_REV', '04')
NOBAKE = '--no-bake' in sys.argv
OUT = 'chars3g-rel-03n' if NOBAKE else 'chars3g-rel-03'
os.environ['W24_C3_OUT'] = OUT
os.environ['W24_C3_EXTRA'] = '1'
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_convert3 as C3  # noqa: E402

W24 = C3.X.W24
FULL, RZ, DST = W24 / 'chars3g-full-02', W24 / 'chars3g-rz-01', W24 / OUT
LIMIT = 8.0


def sha(b):
    return hashlib.sha256(b).hexdigest()


def src_of(key):
    if not NOBAKE and (RZ / key / 'pack-manifest.json').is_file() and '-race' not in key:
        return RZ / key
    return FULL / key


def keys():
    return sorted(p.name for p in FULL.iterdir() if (p / 'pack-manifest.json').is_file())


def tralks(pack):
    return sorted(p for p in (pack / 'romfs').rglob('*.tralk'))


def build_one(key):
    src, out = src_of(key), DST / key
    if (out / 'pack-manifest.json').is_file():
        return 'kept'
    man = json.loads((src / 'pack-manifest.json').read_text(encoding='utf-8'))
    eyes = ((man.get('v3') or {}).get('eyes') or {}).get('eyes')
    tmp = DST / (key + '.tmp')
    if tmp.exists():
        import shutil
        shutil.rmtree(tmp)
    n = 0
    for f in sorted(p for p in src.rglob('*') if p.is_file()):
        rel = f.relative_to(src)
        t = tmp / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        if rel.suffix == '.tralk' and eyes:
            raw, _ = C3.limit_eye_gaze(f.read_bytes(), eyes)
            t.write_bytes(raw)
            key_rel = rel.relative_to('romfs').as_posix()
            man['files'][key_rel] = {'bytes': len(raw), 'sha256': sha(raw)}
            n += 1
        elif rel.name == 'pack-manifest.json':
            continue
        else:
            os.link(f, t)
    if eyes:
        man['v3']['eyes']['limit_degrees'] = LIMIT
    man['td_rel03'] = {'source': src.parent.name + '/' + src.name, 'gaze_cap_degrees': LIMIT if eyes else None,
                       'tralk_patched': n, 'bake': src.parent.name == 'chars3g-rz-01'}
    man['native_verified'] = False
    (tmp / 'pack-manifest.json').write_text(json.dumps(man, indent=1) + '\n', encoding='utf-8')
    tmp.rename(out)
    return f'{n} tralk' + (' +RZ' if man['td_rel03']['bake'] else '')


def build(only=None):
    DST.mkdir(exist_ok=True)
    for name in ('keys.json',):
        t = DST / name
        if not t.exists():
            os.link(FULL / name, t)
    log = Path('D:/Games/Paldea/temp/td/build-%s.log' % OUT)
    for k in keys():
        if only and not re.search(only, k):
            continue
        r = build_one(k)
        with open(log, 'a') as f:
            f.write(f'{k}\t{r}\n')
    print('built', len(list(DST.glob('*/pack-manifest.json'))), 'packs in', DST)


def verify():
    bad, nt, nb = [], 0, 0
    for k in keys():
        out, src = DST / k, src_of(k)
        if not (out / 'pack-manifest.json').is_file():
            bad.append((k, 'missing')); continue
        man = json.loads((out / 'pack-manifest.json').read_text(encoding='utf-8'))
        sm = json.loads((src / 'pack-manifest.json').read_text(encoding='utf-8'))
        eyes = ((sm.get('v3') or {}).get('eyes') or {}).get('eyes')
        nb += src.parent.name == 'chars3g-rz-01'
        files = {p.relative_to(out / 'romfs').as_posix(): p for p in (out / 'romfs').rglob('*') if p.is_file()}
        if set(files) != set(man['files']) or set(files) != set(sm['files']):
            bad.append((k, 'file set')); continue
        for rel, p in files.items():
            raw = p.read_bytes()
            if sha(raw) != man['files'][rel]['sha256']:
                bad.append((k, 'hash ' + rel)); break
            sp = (src / 'romfs' / rel).read_bytes()
            if rel.endswith('.tralk') and eyes:
                nt += 1
                want, _ = C3.limit_eye_gaze(sp, eyes)
                if raw != want:
                    bad.append((k, 'tralk ' + rel)); break
            elif raw != sp:
                bad.append((k, 'changed ' + rel)); break
        # only tralk differs from source manifest
        diff = [r for r in man['files'] if man['files'][r] != sm['files'].get(r)]
        if any(not r.endswith('.tralk') for r in diff):
            bad.append((k, 'manifest diff'))
    print(json.dumps({'set': OUT, 'packs': len(keys()), 'tralk_limited': nt, 'rz_packs': nb, 'problems': bad[:10], 'n_bad': len(bad)}))
    return not bad


def sample():
    ks = ['tr0040_friend-tr0040_00', 'tr0360_tanpan-tr0360_00', 'tr1510_villagerf-tr1510_00', 'tr0050_junior-tr0050_00',
          'tr0360_tanpan-tr0360_00-race01']
    for k in ks:
        print(json.dumps(C3.check(k)))


if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'build':
        build(sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None)
    elif m == 'verify':
        sys.exit(0 if verify() else 1)
    elif m == 'sample':
        sample()
