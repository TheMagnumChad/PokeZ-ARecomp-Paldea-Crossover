"""XU stance test B v2 (ground): every copy of Nemona's court-centre pose at the court surface (27.49), not the sand.

v1 (xu-stance-ground-01, spec 87xs2) lifted only the 9 placement_npc_spawner_transform rows; W6C_build says those rows
only MIRROR the pose (AttachTransformEnable false) and the spawner scene object's pose is authoritative. Her pose
(2519.6, 27.405, -729.3) also lives in:
  * ek5 p1_wrlv_ek_spawn(.trscn/_0.trscn)               - her spawner object (ek5 store, not overridden by the run)
  * bae_pld_qf_bch_01(.trscn/_0.trscn) battle_pos_group  - the court's battle area (VH writes it into the test overlay
                                                          from QF estate_geometry court_centre; trainer/player battle
                                                          positions hang off it; extras are copied after it, later wins)
All come from QF_estate.floor() = SV sand heightfield (27.405) under the court (court collider/paint 27.490).
    XU_stance_ground2.py build -> private/xu-stance-ground-02 + spec vhn-87xs3 (87xs1 minus IK-off); --check
"""
import hashlib, json, struct, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402
import XU_stance_ground as G1  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
NAME = 'xu-stance-ground-02'
EK5 = Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs')
SPAWN = 'world/ik_scene/field/area/p1_wrlv/sub_scene/p1_wrlv_ek_npc/p1_wrlv_ek_spawn_/p1_wrlv_ek_spawn{}.trscn'
BAE = 'world/ik_scene/field/area/p1_wrlv/sub_scene/p1_wrlv_event_battle_area/bae_pld_qf_bch_01_/bae_pld_qf_bch_01{}.trscn'
BAE_SRC = PRIV / 'unified-za-qa/vhn-full10/data/mods/ek5/romfs'     # = the VH overlay copy in vhn-86xu1 (sha below)
BAE_SHA = '0d8619f62892dc3e2ad072bfd7dde0a1acfbb369663b87270ef6d2a0ae8582d7'
XYZ = struct.pack('<3f', 2519.6001, 27.405, -729.3)
Y = 27.49
DST = '87xs3'
PURPOSE = ('XU vhn-87xs3: stance test B v2 (ground). vhn-87xs1 without IK-off, plus xu-stance-ground-02: Nemona\'s '
           'court-centre pose y 27.405 (SV sand) -> 27.49 (court collider = paint; player stands at 27.5) in all copies: '
           'ek5 spawner scene (authoritative pose), the 9 transform mirror rows, and the battle area\'s '
           'battle_pos_group (trainer/player battle positions). Read: f16000-f16900 soles on the paint, whole feet, '
           'relaxed SV stance => spawn/battle height is the cause; f8900 planted. Supersedes 87xs2 (rows only).')


def patch(raw, n_expected):
    b = bytearray(raw)
    near = lambda v: abs(v[0] - 2519.6) < 1e-3 and abs(v[1] - 27.405) < 1e-3 and abs(v[2] + 729.3) < 1e-3  # noqa: E731
    offs = [i for i in range(0, len(b) - 11) if near(struct.unpack_from('<3f', b, i))]   # float32 copies differ in the last bit
    assert len(offs) == n_expected, (len(offs), n_expected)
    for o in offs:
        struct.pack_into('<f', b, o + 4, Y)
    return bytes(b)


def build_files():
    files = {G1.REL: G1.build_bytes()[0]}
    for suf in ('', '_0'):
        files[SPAWN.format(suf)] = patch((EK5 / SPAWN.format(suf)).read_bytes(), 1)
        raw = (BAE_SRC / BAE.format('')).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == BAE_SHA, 'VH battle area changed; re-check'
        files[BAE.format(suf)] = patch(raw, 2)
    return files


if __name__ == '__main__':
    files = build_files()
    for k, v in files.items():
        print(k.split('/')[-1], len(v))
    if sys.argv[1:] == ['build']:
        out, spec = PRIV / NAME, VH / f'vhn-{DST}-spec.json'
        if out.exists() or spec.exists():
            raise SystemExit('output exists; refusing')
        for k, v in files.items():
            (out / 'romfs' / k).parent.mkdir(parents=True, exist_ok=True)
            (out / 'romfs' / k).write_bytes(v)
        (out / f'{NAME}.json').write_text(json.dumps({'source': 'XU_stance_ground2.py', 'files': {
            k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in files.items()}}, indent=1))
        print(clone('87xs1', DST, PURPOSE, drop=['xu-stance-ik-off'], add=[f'{NAME}/{NAME}.json']))
    elif sys.argv[1:] != ['--check']:
        raise SystemExit(__doc__)
