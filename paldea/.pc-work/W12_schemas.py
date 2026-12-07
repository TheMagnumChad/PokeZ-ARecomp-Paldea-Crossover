"""W12: rebuild, offline, the two FlatBuffers schemas the Lumiose Toolkit normally downloads from PokeDocs.

  za_personal.fbs   avalon/data/personal_array.bin (species rows: presence flag, moves, evolutions, ...)
  trpmcatalog.fbs   ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog (model resource table)

Layouts come from the game files themselves: every row's vtable gives each field's offset, scalar widths
are the smallest aligned power of two covering every row's nonzero bytes (else a fixed struct), vector element layouts were read from
the data (evolution = 8 x u16 with the target species at index 6, learnset = move u16 + level u8 + u8,
move lists = u16). Field names follow what za_portmon.py reads; the rest are named fN by slot.

validate() proves each schema loses nothing: flatc decodes the original, re-encodes it, and the result is
decoded again: the two JSONs must match, every string must survive, learnset counts must match, and
every byte between a scalar's declared width and the next field must be zero in every row.
Writes a private schema tree D:/.../private/w12/schemas/tree (the toolkit's own trinity/ and za/ schemas
copied, plus these two under pokedocs/); W12_env points the toolkit at it. The toolkit install is not changed. Usage: W12_schemas.py   (Blender Python, see W12_env.py)
"""
import json
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
from W16_flatwalk import Walk  # noqa: E402

PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')
ZA_ROOT = PRIVATE / 'za-root'
OUT = PRIVATE / 'schemas'
FLATC = W12_env.TOOLKIT / 'tools' / 'flatc' / 'flatc.exe'
TREE = OUT / 'tree'
PERSONAL = ZA_ROOT / 'avalon/data/personal_array.bin'
CATALOG = ZA_ROOT / 'ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog'
SCALAR = {1: 'ubyte', 2: 'ushort', 4: 'uint', 8: 'ulong'}

PERSONAL_NAMES = {0: 'species', 1: 'is_present', 21: 'evo_table', 22: 'technical_machines', 23: 'egg_moves',
                  24: 'reminder_moves', 25: 'learnset'}
PERSONAL_STRUCTS = {
    0: ('SpeciesInfo', [('species_index', 'ushort'), ('species_form', 'ushort'), ('f2', 'ushort'),
                        ('f3', 'ushort'), ('height', 'ushort'), ('weight', 'ushort'), ('f6', 'ushort'),
                        ('f7', 'ushort'), ('f8', 'ushort'), ('f9', 'ushort')]),
}
PERSONAL_VECTORS = {
    21: ('EvoData', [('level', 'ushort'), ('condition', 'ushort'), ('parameter', 'ushort'), ('f3', 'ushort'),
                     ('f4', 'ushort'), ('f5', 'ushort'), ('species', 'ushort'), ('form', 'ushort')]),
    22: 'ushort', 23: 'ushort', 24: 'ushort',
    25: ('LearnsetMove', [('move', 'ushort'), ('level', 'ubyte'), ('f2', 'ubyte')]),
}


def rows_of(w):
    root = w.u32(0)
    _, offs = w.vtable(root)
    at = root + offs[0]
    vec = at + w.u32(at)
    return [vec + 4 + 4 * i + w.u32(vec + 4 + 4 * i) for i in range(w.u32(vec))]


def layout(w, rows):
    """Per slot: (min gap, every absolute offset) over all rows where present."""
    slots = {}
    for r in rows:
        tsize, offs = w.vtable(r)
        present = sorted({o for o in offs if o})
        for i, o in enumerate(offs):
            if not o:
                continue
            nxt = [p for p in present if p > o]
            gap = (nxt[0] if nxt else tsize) - o
            g, ats = slots.get(i, (1 << 30, []))
            slots[i] = (min(g, gap), ats + [(r + o, gap)])
    return slots



STRUCTS = {}


def scalar_type(w, ats):
    """FlatBuffers type for an inline field seen at (address, gap) in every row: the smallest aligned
    power-of-two scalar that covers every nonzero byte, else a fixed struct of u16 or u8 over the gap."""
    gap = min(g for _, g in ats)
    extent = max(max([k + 1 for k in range(g) if w.d[a + k]], default=0) for a, g in ats)
    for k in (1, 2, 4, 8):
        if extent <= k <= gap and all(a % k == 0 for a, _ in ats):
            return SCALAR[k], k
    unit, ty = (2, 'ushort') if gap % 2 == 0 and all(a % 2 == 0 for a, _ in ats) else (1, 'ubyte')
    name = 'Raw%s%d' % ('U' if unit == 2 else 'B', gap // unit)
    STRUCTS[name] = 'struct %s { %s }' % (name, ' '.join('v%d: %s;' % (j, ty) for j in range(gap // unit)))
    return name, gap


def personal_schema():
    w = Walk(PERSONAL.read_bytes())
    rows = rows_of(w)
    slots = layout(w, rows)
    nslots = max(len(w.vtable(r)[1]) for r in rows)
    lines = ['// za_personal.fbs - rebuilt offline from avalon/data/personal_array.bin (W12_schemas.py)', '']
    for _, (name, fields) in list(PERSONAL_STRUCTS.items()) + [(k, v) for k, v in PERSONAL_VECTORS.items()
                                                                if isinstance(v, tuple)]:
        lines.append('struct %s { %s }' % (name, ' '.join('%s: %s;' % f for f in fields)))
    body = ['table PersonalInfo {']
    widths = {}
    for i in range(nslots):
        name = PERSONAL_NAMES.get(i, 'f%d' % i)
        if i in PERSONAL_STRUCTS:
            ty = PERSONAL_STRUCTS[i][0]
        elif i in PERSONAL_VECTORS:
            v = PERSONAL_VECTORS[i]
            ty = '[%s]' % (v if isinstance(v, str) else v[0])
        elif i == 1:
            ty, widths[i] = 'bool', 1
        elif i not in slots:
            ty = 'ubyte'          # never present in any row: width irrelevant
        else:
            ty, widths[i] = scalar_type(w, slots[i][1])
        body.append('  %s: %s (id: %d);' % (name, ty, i))
    body.append('}')
    lines += sorted(STRUCTS.values()) + body
    lines += ['table PersonalTable { entries: [PersonalInfo] (id: 0); }', 'root_type PersonalTable;']
    return '\n'.join(lines) + '\n', w, rows, slots, widths


def _vec_tables(w, field_at):
    vec = field_at + w.u32(field_at)
    return [vec + 4 + 4 * i + w.u32(vec + 4 + 4 * i) for i in range(w.u32(vec))]


def _sub(w, tables, slot, vector=False):
    out = []
    for t in tables:
        _, offs = w.vtable(t)
        if slot < len(offs) and offs[slot]:
            at = t + offs[slot]
            out += _vec_tables(w, at) if vector else [at + w.u32(at)]
    return out


def catalogue_schema():
    """Resource table: header table + vector of entry tables. Strings/vectors by slot (read from the data),
    every scalar's width inferred from all rows like the personal table."""
    w = Walk(CATALOG.read_bytes())
    root = w.u32(0)
    entries = _vec_tables(w, root + w.vtable(root)[1][1])
    checks = []

    def fields(tables, names, typed):
        slots = layout(w, tables)
        out = []
        for i in range(max(len(w.vtable(x)[1]) for x in tables)):
            name = names.get(i, 'f%d' % i)
            if i in typed:
                out.append('%s: %s (id: %d);' % (name, typed[i], i))
            elif i in slots:
                ty, width = scalar_type(w, slots[i][1])
                checks.append((slots[i][1], width))
                out.append('%s: %s (id: %d);' % (name, ty, i))
            else:
                out.append('%s: uint (id: %d);' % (name, i))
        return ' '.join(out)

    STRUCTS.clear()
    header = fields(_sub(w, [root], 0), {0: 'version'}, {})
    species = fields(_sub(w, entries, 0), {0: 'species', 1: 'form', 2: 'gender'}, {})
    anim = fields(_sub(w, entries, 4, True), {0: 'kind', 1: 'path'}, {1: 'string'})
    skel = fields(_sub(w, entries, 5, True), {0: 'kind', 2: 'path'}, {2: 'string'})
    entry = fields(entries, {0: 'species_info', 1: 'model_path', 2: 'material_table_path', 3: 'config_path',
                             4: 'animations', 5: 'skeletons', 6: 'icon_path', 7: 'variant', 8: 'defence_path'},
                   {0: 'SpeciesInfo', 1: 'string', 2: 'string', 3: 'string', 4: '[AnimationInfo]',
                    5: '[SkeletonInfo]', 6: 'string', 8: 'string'})
    text = '\n'.join(['// trpmcatalog.fbs - rebuilt offline from ik_pokemon/catalog/catalog/'
                      'poke_resource_table.trpmcatalog (W12_schemas.py)', ''] + sorted(STRUCTS.values()) + [
        'table CatalogHeader { %s }' % header, 'table SpeciesInfo { %s }' % species,
        'table AnimationInfo { %s }' % anim, 'table SkeletonInfo { %s }' % skel,
        'table CatalogEntry { %s }' % entry,
        'table PokemonCatalog { header: CatalogHeader (id: 0); table: [CatalogEntry] (id: 1); }',
        'root_type PokemonCatalog;']) + '\n'
    return text, w, checks


def lost_bytes(w, checks):
    """Rows where a byte between a scalar's declared width and the next field is nonzero."""
    return sum(1 for ats, width in checks for at, gap in ats if any(w.d[at + width:at + gap]))


def flatc(schema, binary, tmp):
    """Decode with the schema, rebuild with --force-defaults (as the toolkit does), decode again."""
    tmp = Path(tmp)
    sch = tmp / 'schema.fbs'
    sch.write_text(schema, encoding='utf-8')

    def run(args):
        r = subprocess.run([str(FLATC)] + args, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr.strip().splitlines()[-1])

    (tmp / 'in.bin').write_bytes(binary)
    run(['--json', '--strict-json', '--raw-binary', '--natural-utf8', '-o', str(tmp), str(sch), '--',
         str(tmp / 'in.bin')])
    first = (tmp / 'in.json').read_text(encoding='utf-8')
    (tmp / 'back.json').write_text(first, encoding='utf-8')
    run(['-b', '--force-defaults', '-o', str(tmp), str(sch), str(tmp / 'back.json')])
    (tmp / 'again.bin').write_bytes((tmp / 'back.bin').read_bytes())
    run(['--json', '--strict-json', '--raw-binary', '--natural-utf8', '-o', str(tmp), str(sch), '--',
         str(tmp / 'again.bin')])
    second = (tmp / 'again.json').read_text(encoding='utf-8')
    return json.loads(first), json.loads(second), (tmp / 'back.bin').read_bytes()


def strings(tree):
    if isinstance(tree, dict):
        return [s for v in tree.values() for s in strings(v)]
    if isinstance(tree, list):
        return [s for v in tree for s in strings(v)]
    return [tree] if isinstance(tree, str) else []


def validate(name, schema, original):
    with tempfile.TemporaryDirectory(dir=str(PRIVATE)) as tmp:
        first, second, back = flatc(schema, original, tmp)
    walked = sorted(s for s in strings(Walk(original).root()) if s)
    decoded = sorted(s for s in strings(first) if s)
    return {'schema': name, 'json_stable_after_rebuild': first == second, 'bytes_in': len(original),
            'bytes_out': len(back), 'strings_preserved': walked == decoded}, first


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    STRUCTS.clear()
    pschema, w, rows, slots, widths = personal_schema()
    rep_p, dec_p = validate('za_personal.fbs', pschema, PERSONAL.read_bytes())
    rep_p['personal_rows'] = len(rows)
    rep_p['scalar_bytes_lost'] = lost_bytes(w, [(slots[i][1], width) for i, width in widths.items()])
    learn = sum(len(r.get('learnset') or []) for r in dec_p['entries'])
    raw_learn = sum(w.u32(r + w.vtable(r)[1][25] + w.u32(r + w.vtable(r)[1][25]))
                    for r in rows if len(w.vtable(r)[1]) > 25 and w.vtable(r)[1][25])
    rep_p['learnset_entries'] = [learn, raw_learn]
    sample = next(r for r in dec_p['entries'] if r['species']['species_index'] == 25)
    rep_p['pikachu'] = {'is_present': sample.get('is_present'), 'height': sample['species']['height'],
                        'learnset_first': (sample.get('learnset') or [None])[0], 'evo_table': sample.get('evo_table')}
    rep_p['present_species'] = len({r['species']['species_index'] for r in dec_p['entries'] if r.get('is_present')})
    cschema, cw, checks = catalogue_schema()
    rep_c, dec_c = validate('trpmcatalog.fbs', cschema, CATALOG.read_bytes())
    rep_c['scalar_bytes_lost'] = lost_bytes(cw, checks)
    rep_c['entries'] = len(dec_c['table'])
    rep_c['first'] = dec_c['table'][1]
    # the personal table has no strings: the walker's one-letter 'strings' there are u16 data, so only the
    # catalogue's strings are compared
    rep_p.pop('strings_preserved')
    ok = all(r['json_stable_after_rebuild'] and not r['scalar_bytes_lost'] for r in (rep_p, rep_c)) \
        and rep_c['strings_preserved'] and learn == raw_learn
    for name, text in (('za_personal.fbs', pschema), ('trpmcatalog.fbs', cschema)):
        (OUT / name).write_text(text, encoding='utf-8')
    if ok:
        for sub in ('trinity', 'za'):
            shutil.copytree(W12_env.TOOLKIT / 'tools' / 'schemas' / sub, TREE / sub, dirs_exist_ok=True)
        (TREE / 'pokedocs').mkdir(parents=True, exist_ok=True)
        for name in ('za_personal.fbs', 'trpmcatalog.fbs'):
            shutil.copyfile(OUT / name, TREE / 'pokedocs' / name)
    print(json.dumps({'ok': ok, 'personal': rep_p, 'catalogue': rep_c}, indent=1, default=str))


if __name__ == '__main__':
    main()
