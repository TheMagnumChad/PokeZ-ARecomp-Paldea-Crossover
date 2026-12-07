"""VT5: W6L Fix 19 legality with the W12 pin's served forms as 'packed' (the stock-pack-only rule is outdated: the
port serves W12 species). packed = (dev, form) with a model in the pin's catalogue AND present in the pin's personal.
  python VT5_legal_pin.py check [PIN_ROMFS]   vt4 trdata (patched onto vx-proven-merge-02) + W6T btl, before/after
Same rule as the unapplied patch temp/vt/patches/W6L_party_legal-pin.patch (env W6L_PIN_PACKED=<pin romfs>)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
PIN = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs')


def pin_packed(root=PIN):
    import W12Q_coverage as Q
    import W20_moves03 as M
    root = Path(root)
    pers = M.za_personal((root / 'avalon/data/personal_array.bin').read_bytes())
    return frozenset(k for k in set().union(*Q.folder_forms(root).values()) if (r := pers.get(k)) and r['present'])


def check(root=PIN):
    import VX_candidates as vx
    import VT3_w6t_compass as V3
    import W6L_party_legal as L
    patch = json.loads((V3.PRIVATE / 'vt4-w6t-compass-02/vxpatch' / (V3.REL + '.json')).read_text(encoding='utf-8'))
    trd = vx.apply_patch(V3.REL, patch, (V3.MERGE / V3.REL).read_bytes())
    btl = (V3.STOCK / V3.BTL).read_bytes()
    personal = (Path(root) / 'avalon/data/personal_array.bin').read_bytes()
    for label, packed in (('stock-pack rule (today)', frozenset()), ('pin forms as packed', pin_packed(root))):
        r = L.check_rows(trd, btl, personal=personal, packed=packed)
        print(f"{label}: checked {r['checked']} trids, illegal slots {r['bad_count']}, e.g. {r['bad'][:2]}")


if __name__ == '__main__':
    if sys.argv[1:2] == ['check']:
        check(sys.argv[2] if len(sys.argv) > 2 else PIN)
    else:
        raise SystemExit(__doc__)
