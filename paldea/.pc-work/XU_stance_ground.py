"""XU stance test B (ground): Nemona's court spawn at the court's surface height instead of the sand's.

Data (XU_court_heights.py): the court collider top = the painted court = 27.490 m everywhere on the paint; the beach
sand terrain collider under it is 27.404-27.428 (6-9 cm lower). Her placement (npc_pld_ek_estate_nemona, RF/QF
estate_geometry court_centre, ek5 placement_npc_spawner_transform row) is (2519.6, 27.405, -729.3): QF_estate.floor()
took the SV sand heightfield, not the court model on top of it. The player stands at y 27.5 (game.log [position]).
So where she is put back on her spawn point after the battle her origin is 8.5 cm under the paint. Fix tested: that
row's y = 27.49. Nothing else changed.

    XU_stance_ground.py build  -> private/xu-stance-ground-01 + spec vhn-87xs2 (clone of vhn-87xs1 minus the IK-off
                                  layer); refuses existing outputs
    XU_stance_ground.py --check
"""
import hashlib, json, struct, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
NAME = 'xu-stance-ground-01'
REL = ('world/ik_data/field/spawner_transform_data/placement_npc_spawner_transform/placement_npc_spawner_transform/'
       'placement_npc_spawner_transform_array.bin')
SRC = Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs') / REL
ROW = struct.pack('<3f', -729.3, 27.405, 2519.6001)       # stored z, y, x
COURT_Y = 27.49
DST = '87xs2'
PURPOSE = ('XU vhn-87xs2: stance test B (ground). vhn-87xs1 without the IK-off layer, plus xu-stance-ground-01: '
           'the 9 spawner rows at her court-centre spawn (Nemona variants), y 27.405 (SV sand) -> 27.49 (court collider = painted surface; player stands at 27.5). '
           'Read: f16000-f16900 soles on the paint, feet whole, relaxed SV stance => the 8.5 cm low spawn height is '
           'the cause; f8900 unchanged/planted. Unchanged tiptoe => not the spawn height (compare 87xs1 IK-off).')


def build_bytes():
    raw = bytearray(SRC.read_bytes())
    offs = [i + 4 for i in range(len(raw) - 11) if raw[i:i + 12] == ROW]
    assert len(offs) == 9, len(offs)          # 9 spawner rows share her court-centre point; all stand on the paint
    for o in offs:
        struct.pack_into('<f', raw, o, COURT_Y)
    assert ROW not in raw
    return bytes(raw), offs


if __name__ == '__main__':
    data, off = build_bytes()
    print(NAME, len(data), [hex(o) for o in off], hashlib.sha256(data).hexdigest()[:12])
    if sys.argv[1:] == ['build']:
        out, spec = PRIV / NAME, VH / f'vhn-{DST}-spec.json'
        if out.exists() or spec.exists():
            raise SystemExit('output exists; refusing')
        p = out / 'romfs' / REL
        p.parent.mkdir(parents=True)
        p.write_bytes(data)
        (out / f'{NAME}.json').write_text(json.dumps({'source': 'XU_stance_ground.py (ek5 transform, Nemona y)',
            'files': {REL: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}}}, indent=1))
        print(clone('87xs1', DST, PURPOSE, drop=['xu-stance-ik-off'], add=[f'{NAME}/{NAME}.json']))
    elif sys.argv[1:] != ['--check']:
        raise SystemExit(__doc__)
