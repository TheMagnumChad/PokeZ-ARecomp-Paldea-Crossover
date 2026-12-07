"""XR17: XR_item_tables.py's inventory + item map written in the column layout XR_item_balls.py reads (helper XK's
temp/xk/item-balls.tsv + item-map.tsv), from the player's own SV and Z-A copies, so the item-ball install step no longer
depends on XK's temp files. The item map is XR_item_tables.item_map (unchanged) over every SV item id (XR_item_balls.SUBST needs ids no ball holds).
The inventory is read here, not with XR_item_tables.ball_rows: that one's heuristic property-sheet dump misses itemNo on
155 of 2823 balls and keeps the wrong name string; this reads itemInfo with BZ_transitions.map_change as XK did
(full-precision positions, the template root's name, scene_index = index among all scene objects).
Columns written are the ones XR_item_balls reads (scene_index, object_name, tile, x, y, z, sv_item, quantity / sv_item,
symbol, za_item, rule).
  XR_item_tables_xk.py OUT_DIR       -> OUT_DIR/item-balls.tsv, OUT_DIR/item-map.tsv"""
import re, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_item_tables as T  # noqa: E402



def ball_rows():
    """Every ObjectTemplate whose property sheet carries itemInfo, read with BZ_transitions' map reader (itemInfo.itemNo,
    .num; position from the template root; name = the root's string 0; scene_index = index among all scene objects)."""
    import BZ_transitions as bz, W4V_layers as L, W4_scene_write as W
    reg = L.region('p1_wrld')
    rows = []
    for index, o in enumerate(W.parse(bytes(L.violet([T.SCENE])[T.SCENE]))['objects']):
        if o['type'] != 'trinity_ObjectTemplate':
            continue
        root = bz.reader(o['payload']).root
        props = {}
        for c in o['children']:
            if c['type'] == 'trinity_PropertySheet':
                props.update(bz.map_change(bz.reader(c['payload']).root))
        if 'itemInfo' not in props:
            continue
        _, _, pos = bz.srt(root, o['type'])
        rows.append({'scene_index': index, 'name': bz.string(root, 0), 'tile': L.tile_of(reg, pos[0], pos[2]) or 'other',
                     'x': pos[0], 'y': pos[1], 'z': pos[2], 'item': props['itemInfo']['itemNo'], 'num': props['itemInfo']['num']})
    return rows


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    balls = ball_rows()
    imap, _, _ = T.item_map(set(range(0, 3000)) | {b['item'] for b in balls})
    lines = ['scene_index\tobject_name\ttile\troute\tx\ty\tz\tsv_item\tquantity']
    for i, b in enumerate(balls, 1):
        lines.append('\t'.join(map(str, [i, b['name'], b['tile'], b['tile'] in T.ROUTE, b['x'], b['y'], b['z'], b['item'], b['num']])))
    (out / 'item-balls.tsv').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    ml = ['sv_item\tsymbol\tname\tpocket\tza_item\trule'] + ['\t'.join(map(str, [v['sv_item'], v['symbol'], v['name'], v['pocket'],
                                                                                  v['za_item'], v['rule']])) for v in imap.values() if v['symbol']]
    (out / 'item-map.tsv').write_text('\n'.join(ml) + '\n', encoding='utf-8')
    print(out, len(balls), 'balls,', len(ml) - 1, 'items')


if __name__ == '__main__':
    main(sys.argv[1])
