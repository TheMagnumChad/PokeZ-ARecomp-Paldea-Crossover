"""WJ r16: one command to regenerate the dex habitat layer when the spawn helper ships new wild + town layers.

What depends on what: wj-habitat-time-NN = CT's sealed habitat stage (place lines + pokedex_sp_distribution from SV's own
habitat data) + time lines from Compass pokedata rows (the same Violet+Compass rows the spawn builder AO/W5 uses;
port encount rows carry no time condition, so time must keep coming from these rows). A new wild/town layer changes
WHICH Paldea species/forms really spawn, not the SV habitat text. So the command:
  1. --refresh-compass (when the spawn helper moved to a new Compass build): drops the Compass pokedata caches;
  2. rebuilds the time layer under a new label (WJ_habitat_layer.build, inputs unchanged otherwise);
  3. coverage: every p1_wrld place line (slot, form) against the union of the layers' added encount rows; lists
     lines without a spawn (dex would name a place where nothing spawns) and spawns without a line.
check: the new stage equals a rebuild, and coverage.json equals a recount.
Usage: WJ_habitat_regen.py --wild <layer dir> --town <layer dir> --label wj-habitat-time-02 [--refresh-compass] build|check
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_habitat_layer as H  # noqa: E402

ENCOUNT = 'romfs/world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array.bin'


def spawns(layers):
    import W5R_build as w5r
    schema, stock, _ = w5r.table('encount')
    stock_ids = {r['id'] for r in w5r.rows_of(stock)}
    out = {}
    for layer in layers:
        for r in w5r.rows_of(schema.decode((Path(layer) / ENCOUNT).read_bytes(), enum_names=False)):
            if r['id'] not in stock_ids:
                out.setdefault((r['devNo'], r['formNo']), set()).add(Path(layer).name)
    return out


def coverage(layers):
    lines = set()
    for label in H.bank(H.CT / 'romfs', 'English').labels:
        m = H.LABEL.fullmatch(label)
        if m and m.group(1) == 'p1_wrld':
            lines.add((int(m.group(2)), int(m.group(3))))
    have = spawns(layers)
    return {'layers': [Path(x).name for x in layers], 'place_lines': len(lines), 'spawn_keys': len(have),
            'lines_without_spawn': sorted(f'{s}-{f}' for s, f in lines - set(have)),
            'spawns_without_line': sorted(f'{s}-{f}' for s, f in set(have) - lines)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--wild', required=True)
    ap.add_argument('--town', required=True)
    ap.add_argument('--label', required=True)
    ap.add_argument('--refresh-compass', action='store_true')
    ap.add_argument('cmd', choices=('build', 'check'))
    a = ap.parse_args()
    if not a.label.startswith('wj-habitat-time-') or a.label == 'wj-habitat-time-01':
        raise SystemExit('label must be a new wj-habitat-time-NN')
    H.OUT = H.PRIVATE / a.label
    layers = [a.wild, a.town]
    if a.cmd == 'build':
        if a.refresh_compass:
            for region in H.POKEDATA:
                (H.TEMP / f'compass-pokedata-{region}.pkl').unlink(missing_ok=True)
        H.build()
        m = json.loads((H.OUT / 'manifest.json').read_text(encoding='utf-8'))
        m.update(layer=a.label, spawn_layers=[Path(x).name for x in layers])
        (H.OUT / 'manifest.json').write_text(json.dumps(m, indent=1), encoding='utf-8')
        (H.OUT / 'coverage.json').write_text(json.dumps(coverage(layers), indent=1), encoding='utf-8')
    r = H.check()
    cov = coverage(layers)
    if json.loads((H.OUT / 'coverage.json').read_text(encoding='utf-8')) != cov:
        raise SystemExit('coverage.json differs from a recount')
    print(json.dumps({**r, 'label': a.label, 'lines_without_spawn': len(cov['lines_without_spawn']),
                      'spawns_without_line': len(cov['spawns_without_line'])}))


if __name__ == '__main__':
    main()
