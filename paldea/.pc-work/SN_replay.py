"""Lead-only native replays for the SN all-region fly layer. Thin adapter over BB_replay (read BB_map_travel.md).

Modes (each a fresh slot label, hidden/muted, private save copy, internal scripted input):
  sn-map             open the Paldea map (L toggles Lumiose and back), same plan as BB map, SN tables mounted
  sn-fly-mesa        open Travel Spots in p1_wrld, Down x reviewed count to Mesagoza (South) Pokemon Center, confirm
  sn-fly-lumiose     from p1_wrld press L on the map (Lumiose page), pick the reviewed Lumiose stock spot, confirm
Review gate (as BB): D:/Games/Paldea/pc-agent-20261114/private/chatgpt/SN/menu-review-01.json holds, per mode key
(fly-sn-mesa, fly-sn-lumiose), {"highlight": exact label, "downs": int, "capture_sha256": hash of the reviewed
capture of the list browse run (sn-list-a01, produced by `SN_replay.py sn-list`)}.
  sn-list            browse the SN Travel Spots list without confirming (feeds the review gate)
  check              static plan and mount-inventory checks (no game, no lock)
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BB_replay as bbr  # noqa: E402
import SN_stage as sn  # noqa: E402

stage, replay, draw = bbr.stage, bbr.replay, bbr.draw
REVIEW = sn.OUT.parent / 'menu-review-01.json'
LISTLABEL = 'sn-list-a01'
TARGET = {'fly-sn-mesa': 'PC_03'}          # fallback if PC_03 landing fails the support check: FLY_32 (Mesagoza East Gate)
LABEL = {'sn-map': 'sn-map-a01', 'sn-list': LISTLABEL, 'fly-sn-mesa': 'sn-fly-mesa-a01',
         'fly-sn-lumiose': 'sn-fly-lumiose-a01'}
MODES = tuple(LABEL)
LUMIOSE_MENU = '900:A:10,4300:PLUS:10,4560:L:10,4700:Y:10'      # map -> Lumiose page -> Travel Spots


def rows():
    return json.loads((sn.OUT / 'host/fly_rows.json').read_bytes())


def plans(mode, downs=None):
    if mode == 'fly-sn-lumiose':
        if type(downs) is not int or not 0 <= downs <= len(bbr.BROWSE):
            raise ValueError('Use the reviewed Lumiose list traversal')
        actions = [f'{frame}:DOWN:10' for frame in bbr.BROWSE[:downs]]
        p = bbr.plans('fly-house', 0)
        p['input'] = ','.join([LUMIOSE_MENU, *actions, '7330:A:10', '7690:A:10'])
    else:
        base = {'sn-map': 'map', 'sn-list': 'list', 'fly-sn-mesa': 'fly-house'}[mode]
        p = bbr.plans(base, downs)
    p['label'] = LABEL[mode]
    return p


def mounted_files(mode, manifest):
    files = {}
    for path, proof in manifest['files'].items():
        if path.startswith('romfs/'):
            files[path.split('romfs/', 1)[1]] = (sn.OUT / path, proof)
    if len(files) != 4:
        raise ValueError('Unexpected SN fly overlay inventory (expected jump, building, place_name dat+tbl)')
    return files


def review(mode):
    got = json.loads(REVIEW.read_bytes())[mode]
    downs = got['downs']
    if type(downs) is not int or not 0 <= downs <= len(bbr.BROWSE):
        raise ValueError('Reviewed route is outside the captured menu traversal')
    frame = 4750 if downs == 0 else bbr.BROWSE[downs - 1] + 95
    root = replay.QA / LISTLABEL
    capture = root / f'data/build/frames/frame_{frame:05}.png'
    if bbr.sha256(capture.read_bytes()).hexdigest() != got['capture_sha256']:
        raise ValueError('The reviewed Travel Spots capture changed')
    if mode == 'fly-sn-lumiose':
        return None, downs                      # Lumiose arrival is judged from captures; no p1_wrld pose target
    row = next(r for r in rows()['rows'] if r['id'] == TARGET[mode])
    if got['highlight'] != row['name']:
        raise ValueError('The reviewed menu label does not match the expected destination')
    return row, downs


def run(mode):
    manifest = json.loads((sn.OUT / 'manifest.json').read_bytes())
    for path, proof in manifest['files'].items():
        if sn.digest((sn.OUT / path).read_bytes()) != proof:
            raise ValueError('SN stage changed: ' + path)
    bbr.plans, bbr.mounted_files, bbr.review, bbr.travel_rows = (
        lambda m, d=None: plans({'map': 'sn-map', 'list': 'sn-list'}.get(m, m), d), mounted_files, review,
        lambda: {'points': rows()['rows']})
    internal = {'sn-map': 'map', 'sn-list': 'list'}.get(mode, mode)
    return bbr.run(internal)


def check():
    manifest = json.loads((sn.OUT / 'manifest.json').read_bytes())
    assert len(mounted_files('full', manifest)) == 4
    for m in MODES:
        p = plans(m, 3 if m.startswith('fly-') else None)
        actions = [int(a.split(':')[0]) for a in p['input'].split(',')]
        assert actions == sorted(set(actions)) and actions[-1] < p['stop_frame'], m
        assert len(p['label']) <= 32 and p['label'] == p['label'].lower()
    ids = {r['id']: r for r in rows()['rows']}
    assert ids['PC_03']['name'] == 'Mesagoza (South)' and ids['PC_03']['area'] == 'p1_wrld'
    assert {r['area'] for r in ids.values()} == {'p1_wrld', 'p1_dlc1', 'p1_dlc2'}
    print('SN replay plans and mount inventory passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=(*MODES, 'check'))
    m = cli.parse_args().mode
    if m == 'check':
        check()
    else:
        raise SystemExit(run(m))
