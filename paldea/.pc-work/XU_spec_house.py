"""XU: before/after specs for the worst placed-character heights on the teaser's ground (Poco house door pair).
Cabo Poco house door: Clavell (spawner_pld_ek5_clvpo_01) -24.2 cm and Nemona (nemop) -7.6 cm under the paving
(XU_npc_heights2.py). The teaser lands the player at the beach court (land_beach), ~220 m away, so both specs land the
player ~4 m south-east of the pair instead (w6c_ingredient.travel_position; nothing else of the route changes; the
court talk/battle inputs then play out with nobody to talk to - only the early captures matter).
  vhn-89xh1  vhn-84b + landing at the house door                                   (before)
  vhn-89xh2  vhn-89xh1 + xu-npc-heights-02 ek5 part (transform + spawn scenes)     (after: pair on the paving)
    XU_spec_house.py   (refuses existing labels / manifest)
"""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
LAYER = PRIV / 'xu-npc-heights-02/ek5@c87b927395'
MAN = LAYER / 'xu-npc-heights-02-ek5.json'
LAND = [2305.0, 50.88, -745.5]          # heightfield 50.78 + 0.1 (land_beach convention)
CAPS = list(range(1900, 8800, 400))     # 18 captures before the court part of the route
TEXT = ('Captures f1900-f8700 every 400 (landing + standing by the Poco house door). Look at Clavell and Nemona by the '
        'door: {}. Expect the player (physics) on the paving.')


def manifest():
    if MAN.exists():
        raise SystemExit(f'{MAN} exists; refusing')
    files = {}
    for p in sorted((LAYER / 'romfs').rglob('*')):
        rel = p.relative_to(LAYER / 'romfs').as_posix()
        if p.is_file() and 'battle_area' not in rel:          # VH writes its own battle area; never override it here
            b = p.read_bytes()
            files[rel] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    MAN.write_text(json.dumps({'source': 'XU_npc_heights2.py ek5 part (no battle area)', 'files': files}, indent=1))
    return sorted(files)


def spec(dst, purpose, add=()):
    if (VH / f'vhn-{dst}-spec.json').exists():
        raise SystemExit(f'vhn-{dst} exists; refusing')
    out = clone('84b', dst, purpose, add=add)
    s = json.loads(Path(out).read_text())
    pp = Path(s['command'][-1])
    plan = json.loads(pp.read_text())
    plan['w6c_ingredient']['travel_position'] = LAND
    plan['capture_frames'] = CAPS
    pp.write_text(json.dumps(plan))
    return out


if __name__ == '__main__':
    print(manifest())
    print(spec('89xh1', 'XU vhn-89xh1 (before): vhn-84b landing at the Cabo Poco house door ' + str(LAND) + '. ' +
               TEXT.format('feet sunk into the paving (Clavell ~24 cm: shoes gone; Nemona ~8 cm)')))
    print(spec('89xh2', 'XU vhn-89xh2 (after): vhn-89xh1 + xu-npc-heights-02 ek5 part (transform rows + spawner scene '
               'poses at the collider top). ' + TEXT.format('both standing with whole shoes on the paving'),
               add=['xu-npc-heights-02/ek5@c87b927395/xu-npc-heights-02-ek5.json']))
