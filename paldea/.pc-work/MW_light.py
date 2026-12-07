"""MW: SV-matching interior light for the KA bedroom (p1_ekhm). Static builder, private D: stage `ka-02`.

Why (KA_bedroom.md "MW light"): ka-ek5-wb used Z-A's stock p1_acad selectors (env_interior_24h, env_t1_i001, pointlight)
and rendered overexposed (mean 173/255). SV lights the bedroom with `fel_t01_i01` (lightFile_p1, p2/p3 empty) laid on
SV's own master. SV master tone-maps with mode 2 (toe 0.085/0.5, shoulder 1/0.5/0, gamma 0.967); Z-A master uses mode 3
with other curve controls, so the SV interior file alone is not SV-exact. The SV file is schema compatible with Z-A's
(same group/row names, BC3 reads it with the same reader). Three light files, all in-place vector filters of the
player's own SV files (no values edited):
  ka_svtone         SV master, Global group only, tone-map rows only (mode, toe, shoulder, gamma)
  fel_t01_i01_ka    SV interior file minus the Violet-schema Sky group (43 rows; BC2 showed Z-A applies unknown Sky rows)
  fel_t01_i01_kz    as _ka but also without Global.PfxTonemapMode/Toe/Shoulder/Gamma (Z-A tone curve kept; fallback)
Selector stacks (Z-A applies master -> p1 -> p2 -> p3 per parameter):
  wd: [ka_svtone, fel_t01_i01_ka, '']     we: [fel_t01_i01_kz, '', '']
Probes: the SV room's probemain_diffuse/specular .bntx are copied beside each interior file (same leaf names).
"""
import hashlib
import json
import sys
from pathlib import Path
from struct import pack_into, unpack_from

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
STAGE = PRIVATE / 'ka-02'
SV_INTERIOR_DIR = PRIVATE / 'ek5/overlay/mods/ek5/romfs/light/env/fel_t01_i01'
TONE = ('PfxTonemapMode', 'PfxToeStrength', 'PfxToeLength', 'PfxShoulderStrength', 'PfxShoulderLength',
        'PfxShoulderAngle', 'PfxTonemapGamma')
STACKS = {'wd': ['ka_svtone', 'fel_t01_i01_ka', ''], 'we': ['fel_t01_i01_kz', '', '']}
PROBES = ('probemain_diffuse.bntx', 'probemain_specular.bntx')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def long(p):
    return Path('\\\\?\\' + str(Path(p).resolve()))


def filter_profile(body, spec):
    """spec: {group: {slot: names-to-keep | None (= keep the whole vector)}}. Groups not named are dropped."""
    import BC3_assets as b3
    from probe_world_resources import _Budget, _Reader
    reader = _Reader(memoryview(body), _Budget())
    groups = b3._groups(reader)
    out = bytearray(body)
    for name, slots in spec.items():
        group = groups[name]
        for slot in (3, 4, 5):
            names = slots.get(slot)
            if names is None:
                continue
            rows = b3._rows(reader, group, slot)
            if not set(names) <= set(rows):
                raise ValueError(f'{name} slot {slot}: missing {sorted(set(names) - set(rows))}')
            start = group.pointer(slot, required=True)
            if len(names) > unpack_from('<I', out, start)[0]:
                raise ValueError('filtered vector would grow')
            pack_into('<I', out, start, len(names))
            for i, label in enumerate(names):
                at = start + 4 + i * 4
                pack_into('<I', out, at, rows[label].at - at)
    vec = reader.root.pointer(1, required=True)
    if len(spec) > unpack_from('<I', out, vec)[0]:
        raise ValueError('root group vector would grow')
    pack_into('<I', out, vec, len(spec))
    for i, name in enumerate(spec):
        at = vec + 4 + 4 * i
        pack_into('<I', out, at, groups[name].at - at)
    return bytes(out)


def build():
    """{member: bytes} for every light file of both stacks (deterministic from the player's SV files)."""
    import BC3_assets as b3
    sv = (SV_INTERIOR_DIR / 'fel_t01_i01.trlgt').read_bytes()
    master = b3.get_sources([b3.MASTER])[b3.MASTER][1]
    from probe_world_resources import _Budget, _Reader
    reader = _Reader(memoryview(sv), _Budget())
    groups = b3._groups(reader)
    glob = b3._rows(reader, groups['Global'], 3)
    all_rows = {n: {s: None for s in (3, 4, 5)} for n in groups}
    interior_ka = {n: v for n, v in all_rows.items() if n != 'Sky'}
    interior_kz = {n: dict(v) for n, v in interior_ka.items()}
    interior_kz['Global'] = {3: tuple(n for n in glob if n not in TONE), 4: None, 5: None}
    files = {
        'ka_svtone': filter_profile(master, {'Global': {3: TONE, 4: (), 5: ()}}),
        'fel_t01_i01_ka': filter_profile(sv, interior_ka),
        'fel_t01_i01_kz': filter_profile(sv, interior_kz),
    }
    out = {}
    for name, body in files.items():
        out[f'light/env/{name}/{name}.trlgt'] = body
        if name.startswith('fel_'):
            for leaf in PROBES:
                out[f'light/env/{name}/{leaf}'] = (SV_INTERIOR_DIR / leaf).read_bytes()
    return out


def stage(check=False):
    files = build()
    man = {m: {'sha256': sha(b), 'bytes': len(b)} for m, b in files.items()}
    if check:
        got = json.loads((STAGE / 'manifest.json').read_bytes())
        if got != man:
            raise ValueError('ka-02 differs from a rebuild')
        for m, b in files.items():
            if long(STAGE / 'romfs' / m).read_bytes() != b:
                raise ValueError(f'ka-02 file changed: {m}')
        return {'ok': True, 'files': len(files)}
    if STAGE.exists():
        raise ValueError('ka-02 exists; stages are sealed, use a new name')
    for m, b in files.items():
        t = long(STAGE / 'romfs' / m)
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(b)
    (STAGE / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    return {'ok': True, 'files': len(files), 'stage': str(STAGE)}


def staged(v):
    """{member: bytes} for variant v (wd/we), verified against the ka-02 manifest."""
    man = json.loads((STAGE / 'manifest.json').read_bytes())
    names = {n for n in STACKS[v] if n}
    out = {}
    for m, e in man.items():
        if m.split('/')[2] in names:
            b = long(STAGE / 'romfs' / m).read_bytes()
            if sha(b) != e['sha256']:
                raise ValueError(f'MW staged light changed: {m}')
            out[m] = b
    if not out:
        raise ValueError('MW: no light files for variant')
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    print(json.dumps(stage(check=a == ['--check'])) if a in ([], ['--check']) else __doc__)
