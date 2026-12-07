"""VY: vhn-85x4 = vhn-85x3 + vy74 signposts + vy75 night lights + vy76 plan ruins + vy77 waterfall spray, rebased onto the
newest sealed base vhn-g-6796b7e885; vhn-85x4n = the same at night (XT seed xt-night-2030-01 with VH_HOUR=seed, as XT's vhn-91x*; VH_HOUR=21
changes the ingredient key so the sealed base goes stale; LARECOMP_CLOCK_START only pins the host clock). Built by this script
then re-seeded (spec env + plan supplied_save_seed) + XT's xt-glow-01 (emissive windows, Violet's 24 h graph; vy75 adds
the cast light, additive). Frames (inference; plan travel_position (2521.1, 27.5, -729.3) on the Cabo Poco beach, fixed
teaser camera): lit buildings: house02 base light 49 m, house02 74 m, gate 85 m, lamp post 200 m -> arrival frames
f8900-f9300 and whichever teaser frame faces the house (f12400 candidate); fel_d01 (court) 176 m; waterfall spray nearest
(2582, 57, -1002) 280 m; signpost (2432, 73, -1205) 480 m and ruin arch (2940, 52, -880) 445 m: no current frame is expected
to show them; a travel arm is needed to see them."""
import json, shutil
from pathlib import Path
from LEAD_clone_vh import clone
VH = Path('D:/Games/Paldea/temp/vh'); BASE = '6796b7e885'; SNAP = VH / f'snap-{BASE}'
ADD = [f'{n}/{n}.json' for n in ('vy74-signposts-route', 'vy75-night-lights-route', 'vy76-plan-ruins-route', 'vy77-waterfall-fx-route')]


def rebase(label):
    sp = VH / f'vhn-{label}-spec.json'; s = json.loads(sp.read_text())
    old = Path(s['command'][-1]); new = SNAP / old.name; shutil.copyfile(old, new)
    s['command'][-1] = new.as_posix(); s['env']['VH_OVERLAY'] = f'vhn-g-{BASE}'; sp.write_text(json.dumps(s, indent=1)); print(sp)


for l in ('85x4', '85x4n'):
    assert not (VH / f'vhn-{l}-spec.json').exists(), l
clone('85x3', '85x4', 'VY 85x4: 85x3 + vy74 signposts (16 guideboards) + vy75 night lights (14 fel lights, stock form) + vy76 plan '
      'ruins (38 roots incl. 05_03 cliff ladder) + vy77 waterfall spray (25, stock t4 waterfall g). Day. Expect: Cabo Poco '
      'house/lamp lights faintly on by day (as SV: their .trlgt has no DirectionalLightRate), spray at (2582,57,-1002) if in view. '
      'Signposts/ruins are 300-400 m from the route: probably not in frame.', add=ADD)
rebase('85x4')
clone('85x4', '85x4n', 'VY 85x4n: 85x4 at night (VH_HOUR=21) + xt-glow-01 (emissive glow). Judge vy75: pools of light on the '
      'ground/walls around the Cabo Poco house, lamp post and gate lamps, fel_d01 near the court; glow on windows from XT.',
      add=['xt-glow-01/xt-glow-01.json'], env={'VH_HOUR': '21'})
rebase('85x4n')
