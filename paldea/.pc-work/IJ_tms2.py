"""IJ revision tm-02: IJ_tms on moves-04, so the TMs withheld for held/dropped moves get items, pickups and store rows.

  python -B IJ_tms2.py stage    private D: chatgpt/IJ/tm-02, price-04, tm-text-02 (static; refuses existing tm-02)
  python -B IJ_tms2.py check    rebuild and compare, FO model refcheck
tm-01 / price-03 / tm-text-01 and IJ_tms.py's defaults are left unchanged. Items come from JS moves-01
(item_data = tm-01 + 12 taught moves + the TM000 row).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import IJ_tms as ij  # noqa: E402

PRIVATE = ij.PRIVATE
JS = PRIVATE / 'chatgpt/JS/moves-01'
M4 = PRIVATE / 'w20/moves-04'
OLD = ij.ROOT / 'tm-01'
ij.OUT, ij.PRICE, ij.MOVES = ij.ROOT / 'tm-02', ij.ROOT / 'price-04', M4
ij.TEXT = 'tm-text-02'
CONVERTED = 'converted (moves-03c)'      # IJ_tms's "move is enabled" marker, kept for its filters
REVISED = {}
_build = ij.build


def item_rows(split):
    """JS's item table, checked row by row against moves-04; marks the unblocked split rows converted."""
    import BI_items as bi

    table = (JS / 'romfs' / bi.ZA_ITEMS).read_bytes()
    mapping = json.loads((JS / 'mapping.json').read_bytes())
    waza = (M4 / 'mods/w20m4/romfs' / bi.ZA_MOVES).read_bytes()
    enabled = {bi.scalar(r, 0, 'H') for r in bi.tables(waza) if bi.scalar(r, 1, 'B') == 1}
    unblocked = {r['tm'] for r in mapping['moves']}
    rows = {bi.scalar(r, 0): r for r in bi.tables(table)}
    done = []
    for r in split:
        if r['tm'] == 0:
            r['za_item'] = mapping['tm000']['za_item']
        if r['tm'] in unblocked:
            ij.require(r['sv_move'] in enabled, f'TM{r["tm"]:03}: move not enabled in moves-04')
            r.update(move_work=CONVERTED, withheld=False)
        if r['move_work'] != CONVERTED:
            continue
        row = rows.get(r['za_item'])
        ij.require(row is not None and bi.scalar(row, 5) == 6 and bi.scalar(row, 6) == 1,
                   f'TM{r["tm"]:03}: not a reusable TM row')
        ij.require(r['sv_move'] in enabled and bi.scalar(row, 11) == r['sv_move'], f'TM{r["tm"]:03}: taught move')
        r['withheld'] = False
        done.append(r['tm'])
    REVISED['split'] = split
    return table, done, []


def build():
    files, manifest = _build()
    files['sidecar/tm_split.json'] = ij.encode_json(dict(rows=REVISED['split']))
    new = sorted(set(manifest['item_rows_updated']) - set(json.loads((OLD / 'manifest.json').read_bytes())
                                                          ['item_rows_updated']))
    manifest.update(revision='tm-02', moves_manifest_sha256=ij.digest((M4 / 'overlay-manifest.json').read_bytes()),
                    unblocked_tms=new, files={k: ij.digest(v) for k, v in sorted(files.items())
                                              if k != 'manifest.json'})
    files['manifest.json'] = ij.encode_json(manifest)
    return files, manifest


ij.item_rows, ij.build = item_rows, build


def stage():
    import IN_tm_text

    ij.stage()
    hu, ij.HU = ij.HU, ij.OUT       # IN reads the revised split from the new layer
    try:
        IN_tm_text.stage()
    finally:
        ij.HU = hu
    m = json.loads((ij.OUT / 'manifest.json').read_bytes())
    print(json.dumps(dict(unblocked=m['unblocked_tms'], pickups=len(m['pickups']),
                          store_tms=sum(len(v['tms']) for v in m['stores'].values()))))


if __name__ == '__main__':
    {'stage': stage, 'check': ij.check}[sys.argv[1]]()
