"""XT round 28: xt-qa-row-02 / -03 = xt-qa-row-01's "Poco Hill (QA)" travel row (same key, label, list position: two
Downs in the fly list, as vhn-94hd3) with a different landing, so a proof can land off the court WITHOUT a new VH
overlay (the overlay key hashes the plan's travel_position; a travel-table layer is not in the key).
  02  Poco Path, mid (2430.0, 59.1, -853.0)        cap proof vhn-97xc1   (XU_ground: one walkable surface 59.1)
  03  Los Platos approach (2463.0, 66.8, -1012.0)  despawn proof 97xd0/1 (ground 66.8, continuous north to the Center)
Same sources as -01 (jump table sha ba9f25e4 = vhn-g-6796b7e885's, ek5@c87b927395 map building). Mount after
xg-cabo-poco-01, instead of xt-qa-row-01.   Usage: XT_qa_row2.py build"""
import json, sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XT_qa_row as Q  # noqa: E402

ROWS = {'xt-qa-row-02': (2430.0, 59.1, -853.0), 'xt-qa-row-03': (2463.0, 66.8, -1012.0)}


def build():
    for name, landing in ROWS.items():
        out = Q.PRIV / name
        assert not out.exists(), out
        Q.LANDING = landing
        files, info = Q.compose()
        rows = {}
        for rel, body in files.items():
            p = out / 'romfs' / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body)
            rows[rel] = {'sha256': sha256(body).hexdigest(), 'bytes': len(body)}
        (out / f'{name}.json').write_text(json.dumps({'src': 'XT_qa_row2.py', 'files': rows, 'row': {
            'jump_key': Q.KEY, 'label': Q.LABEL, 'text': Q.TEXT, 'landing': landing}, **info,
            'note': 'xt-qa-row-01 with another landing. Mount after xg-cabo-poco-01 (not with xt-qa-row-01).'}, indent=1))
        print(name, info, landing)


if __name__ == '__main__':
    build()
