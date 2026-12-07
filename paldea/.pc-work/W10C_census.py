"""W10C: census of Z-A stock wardrobe selectors and names (private output)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import AE_player_fit as ae
from W17_msg import Msg
b = ae._Budget()
raw = ae.za_members([*ae.TABLES.values(), ae.ZA_MSG + '.dat', ae.ZA_MSG + '.tbl'], b)
msg = ae.Msg(raw[ae.ZA_MSG + '.dat'], raw[ae.ZA_MSG + '.tbl'])
items = ae.table_rows(ae.data_root(raw[ae.TABLES['item']], b), 0)
groups = ae.table_rows(ae.data_root(raw[ae.TABLES['group']], b), 0)
g = {}
for r in groups:
    s = ae.direct_strings(r)
    try: name = msg.text(s.get(2))
    except Exception: name = None
    g[s.get(0)] = {'gid': r.scalar(1, 'I'), 'label': s.get(2), 'name': name}
out = []
for r in items:
    s = ae.direct_strings(r)
    out.append({'sku': r.scalar(0, 'I'), 'cat': r.scalar(2, 'I'), 'group': s.get(1), 'sel': s.get(3),
                'color': s.get(6), 'gname': g.get(s.get(1), {}).get('name')})
P = ae.PRIVATE / 'w10/W10C/za_wardrobe_census.json'
P.write_text(json.dumps(out, indent=1))
print(len(out))
