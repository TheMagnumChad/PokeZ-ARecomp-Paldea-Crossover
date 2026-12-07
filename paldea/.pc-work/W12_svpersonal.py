"""W12: read Violet's personal table and convert a Violet species row into a Z-A personal row.

Violet's avalon/data/personal_array.bin has the same field order as Z-A's with two extra slots (2, 3), a
24-byte species struct (Z-A: 20) and learnset entries {move u16, level u16} (Z-A: move u16, level u8,
mastery level u8). Slot correspondence Z-A i <-> Violet i (i < 2) or i + 2 (i >= 2) is checked against every
species/form row present in both games (match_report). The schema is inferred from the data exactly like
W12_schemas.personal_schema and validated the same way.

Used by W12_remap.py for species numbered past 1010, which have no Z-A row at all.
"""
import collections
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_schemas as S  # noqa: E402
from W16_flatwalk import Walk  # noqa: E402

from sv_source import fixture_or_selected

SV_SOURCE = fixture_or_selected()
SV_WORK = SV_SOURCE.workspace(S.PRIVATE)
SV_PERSONAL = SV_WORK / 'sv-root/avalon/data/personal_array.bin'
SV_NAMES = {0: 'species', 1: 'is_present', 23: 'evo_table', 24: 'technical_machines', 25: 'egg_moves',
            26: 'reminder_moves', 27: 'learnset'}
SV_STRUCTS = {0: ('SpeciesInfo', [(n, 'ushort') for n in ('species_index', 'species_form', 'f2', 'f3', 'height',
                                                           'weight', 'f6', 'f7', 'f8', 'f9', 'f10', 'f11')])}
SV_VECTORS = {23: S.PERSONAL_VECTORS[21], 24: 'ushort', 25: 'ushort', 26: 'ushort',
              27: ('LearnsetMove', [('move', 'ushort'), ('level', 'ushort')])}


def sv_schema():
    w = Walk(SV_PERSONAL.read_bytes())
    rows = S.rows_of(w)
    slots = S.layout(w, rows)
    S.STRUCTS.clear()
    lines = ['// Violet personal (W12_svpersonal.py, inferred from the data)', '']
    for _, (name, fields) in list(SV_STRUCTS.items()) + [(k, v) for k, v in SV_VECTORS.items() if isinstance(v, tuple)]:
        lines.append('struct %s { %s }' % (name, ' '.join('%s: %s;' % f for f in fields)))
    body = ['table PersonalInfo {']
    widths = {}
    for i in range(max(len(w.vtable(r)[1]) for r in rows)):
        name = SV_NAMES.get(i, 'v%d' % i)
        if i in SV_STRUCTS:
            ty = SV_STRUCTS[i][0]
        elif i in SV_VECTORS:
            v = SV_VECTORS[i]
            ty = '[%s]' % (v if isinstance(v, str) else v[0])
        elif i == 1:
            ty, widths[i] = 'bool', 1
        elif i not in slots:
            ty = 'ubyte'
        else:
            ty, widths[i] = S.scalar_type(w, slots[i][1])
        body.append('  %s: %s (id: %d);' % (name, ty, i))
    body.append('}')
    lines += sorted(S.STRUCTS.values()) + body
    lines += ['table PersonalTable { entries: [PersonalInfo] (id: 0); }', 'root_type PersonalTable;']
    return '\n'.join(lines) + '\n', w, slots, widths


def decode_sv(*, work=None, schema_output=None):
    schema, w, slots, widths = sv_schema()
    with tempfile.TemporaryDirectory(dir=str(work or SV_WORK)) as tmp:
        first, second, _ = S.flatc(schema, SV_PERSONAL.read_bytes(), tmp)
    lost = S.lost_bytes(w, [(slots[i][1], width) for i, width in widths.items()])
    if first != second or lost:
        raise SystemExit('Violet personal schema does not round-trip (lost bytes: %d)' % lost)
    schemas = schema_output or SV_SOURCE.workspace(S.OUT)
    schemas.mkdir(parents=True, exist_ok=True)
    (schemas / 'sv_personal.fbs').write_text(schema, encoding='utf-8')
    return first['entries']


def za_slot_names():
    """Z-A field name -> Violet field name for the plain fields (fN <-> v(N+2))."""
    text = (S.OUT / 'za_personal.fbs').read_text(encoding='utf-8')
    names = {}
    for line in text.splitlines():
        line = line.strip()
        if line.endswith(');') and '(id:' in line:
            name = line.split(':')[0]
            slot = int(line.split('(id:')[1].split(')')[0])
            names[name] = 'v%d' % (slot + 2) if name.startswith('f') else name
    return names


def match_report(za_rows, sv_rows):
    """How often each Z-A field equals its Violet counterpart over species/forms in both tables."""
    sv = {(r['species']['species_index'], r['species']['species_form']): r for r in sv_rows}
    names = za_slot_names()
    stat = collections.Counter()
    total = 0
    for r in za_rows:
        key = (r['species']['species_index'], r['species']['species_form'])
        if key not in sv or not r.get('is_present') or not sv[key].get('is_present'):
            continue
        total += 1
        for zn, vn in names.items():
            if zn.startswith('f') and json.dumps(r.get(zn)) == json.dumps(sv[key].get(vn)):
                stat[zn] += 1
    return total, {k: round(stat[k] / total, 3) for k in sorted(names, key=lambda n: int(n[1:]) if n[1:].isdigit() else -1)
                   if k.startswith('f')}


def convert(sv_row, template, usable_moves, species_map):
    """A Z-A row for a Violet species: plain fields from Violet, Z-A-only words of the species struct from
    `template` (any Z-A row), moves limited to Z-A-usable ones, evolution targets renumbered via
    species_map ({violet dev: z-a slot}), egg moves dropped (Z-A has no eggs)."""
    names = za_slot_names()
    out = json.loads(json.dumps(template))
    for zn, vn in names.items():
        if zn.startswith('f'):
            if vn in sv_row:
                out[zn] = sv_row[vn]
            else:
                out.pop(zn, None)
    sp = dict(template['species'])
    for k in ('species_index', 'species_form', 'f2', 'f3', 'height', 'weight'):
        sp[k] = sv_row['species'].get(k, 0)
    out['species'] = sp
    out['is_present'] = True
    out['learnset'] = [{'move': m['move'], 'level': min(255, m.get('level', 0)),
                        'f2': 10 if m.get('level', 0) <= 1 else min(100, m.get('level', 0) + 3)}
                       for m in sv_row.get('learnset') or [] if m.get('move') in usable_moves]
    out['technical_machines'] = [m for m in sv_row.get('technical_machines') or [] if m in usable_moves]
    out['reminder_moves'] = [m for m in sv_row.get('reminder_moves') or [] if m in usable_moves]
    out['egg_moves'] = []
    evo = []
    for e in sv_row.get('evo_table') or []:
        e = dict(e)
        e['species'] = species_map.get(e.get('species'), e.get('species'))
        evo.append(e)
    out['evo_table'] = evo
    return out


if __name__ == '__main__':
    import W12_env
    zm, pm = W12_env.toolkit()
    za_rows, _ = pm.load(str(S.ZA_ROOT), None, pm.PERSONAL)
    sv_rows = decode_sv()
    total, rates = match_report(za_rows['entries'], sv_rows)
    print(json.dumps({'sv_rows': len(sv_rows), 'shared_present_rows': total, 'field_match_rates': rates}, indent=1))
