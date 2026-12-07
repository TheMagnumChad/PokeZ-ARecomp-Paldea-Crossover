"""XT round 4: pending specs that need switches/rows not on today's runner. Static; nothing launches.

Arms (labels refused if they exist):
  vhn-94wn  wild spawns at noon on the court: xt-wild-01 + xt-daynight-03|sv, LARECOMP_W5R_ZONE_LOTTERY=1, pans
  vhn-94rn  forced rain at noon: xt-rain-01|light, LARECOMP_RW_WEATHER=trace + LARECOMP_RW_TABLE/HASH, pans
  vhn-94hd  area-5 time proof, day (~12:05): travel to the house/QA row, xt-wild-01, pans (Starly day-only)
  vhn-94hn  area-5 time proof, night (~22:05): same at night (Misdreavus/Gastly night-only, Starly absent)
The base is a placeholder: BASE is the 73t4-equivalent spec label on the new VQ base (successor of snap 43a60f17f6),
Round 6: BASE = 96pa (VQ's vhn-96pa = the 90r env, preset Sprigatito, RENDER_THREAD=0, on vhn-g-c2cea37ef2;
LOG_PACE dropped). Optional 3rd arg = Down taps for the QA row (default QA_DOWNS = 2, inferred).
Usage: XT_pending.py seed | dry BASE | make BASE [HOUSE_DOWNS]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XT_daynight as X  # noqa: E402
import XT_specs2 as X2  # noqa: E402

NIGHT = ('xt-night-2030-01', 20 * 3600 + 30 * 60)     # arrival ~22:05
# Predicted list index of "Poco Hill (QA)" in vq-bis-b-01 (inferred, XG's survey confirms): 71d/73s4 show Centrico
# Plaza (0), the appended Cabo row (1), Gare de Lumiose (2): appended rows list ahead of Gare in append order, so
# the QA row (appended after Cabo) should be index 2 = two Downs. Override with `make BASE N`.
QA_DOWNS = 2
WILD = 'xt-wild-poco-01/xt-wild-poco-01.json'      # round 5: court-area cut, not the region layer
QA_ROW = 'xt-qa-row-01/xt-qa-row-01.json'           # "Poco Hill (QA)" travel row, after xg-cabo-poco-01
SV = 'xt-daynight-03/xt-daynight-03.json|sv'
RAIN = 'xt-rain-01/xt-rain-01.json|light'
PANS = X2.PAN_INPUT[len(X.PALDEA_INPUT):]                 # the camera-pan tail shared with 92gn/gv


def rain_env():
    j = json.loads((X.PRIVATE / 'xt-rain-01/xt-rain-01.json').read_text())
    return {'LARECOMP_RW_WEATHER': 'trace', 'LARECOMP_RW_TABLE': j['rw_table'].replace('\\', '/'),
            'LARECOMP_RW_HASH': j['rw_hash']}


def travel(downs):
    # 73t4 boot + map + travel list with `downs` Down taps (73t4 itself uses one Down for the Cabo row)
    return '900:A:10,1850:PLUS:10,2080:Y:10,' + ','.join(f'{2280 + 100 * i}:DOWN:10' for i in range(downs)) + \
        ',2680:A:10,3010:A:10'


def arms(downs):
    wild = {'LARECOMP_W5R_ZONE_LOTTERY': '1', 'LARECOMP_SM_PICK_TRACE': '1'}
    out = [('94wn', 'xt-noon-1030-01', X.PALDEA_INPUT + PANS, X2.PAN_CAPS, (SV, WILD), wild,
            'XT4 wild spawns on the Cabo Poco court at noon (merged Violet+Compass overlay re-bound to the shared '
            'build): expect Wingull/Buizel/Lechonk/Tarountula/Hoppip/Fletchling/Scatterbug/Pawmi within the pans.'),
           ('94rn', 'xt-noon-1030-01', X.PALDEA_INPUT + PANS, X2.PAN_CAPS, (RAIN,), rain_env(),
            'XT4 forced rain at Cabo Poco (all Paldea weights -> Rain): [rw] pick/commit Rain, cloud deck, wet ground, '
            'rain particles.')]
    if downs is not None:
        for lab, seed, what in (('94hd', 'xt-noon-1030-01', 'day: Starly (day-only) and Murkrow absent'),
                                ('94hn', NIGHT[0], 'night: Misdreavus/Gastly (night-only) and Murkrow, no Starly')):
            out.append((lab, seed, travel(downs) + PANS, X2.PAN_CAPS, (SV, WILD, QA_ROW), wild,
                        f'XT4 area-5 time proof via the house/QA travel row, {what}.'))
    return out


def seed():
    name, seconds = NIGHT
    d = X.SEEDS / name
    assert not d.exists(), f'{name} exists'
    raw = (X.SEEDS / X.BASE_SEED / 'save/save_0/main').read_bytes()
    body = X.retime(raw, seconds)
    (d / 'save/save_0').mkdir(parents=True)
    for f in ('main', 'backup'):
        (d / 'save/save_0' / f).write_bytes(body)
    (d / 'receipt.json').write_text(json.dumps({
        'kind': 'user_supplied_za_save', 'source_archive_unchanged': True, 'size': len(body),
        'main_sha256': X.sha(body), 'fixture': f'XT: {X.BASE_SEED} with field clock 0x7b70da66 = {seconds} s '
        f'({seconds / 3600:.3f} h), re-signed; nothing else changed; backup = main'}, indent=1))
    print(name, X.sha(body)[:12])


def make(base, downs, dry):
    import LEAD_clone_vh as C
    for dst, seed_name, inp, caps, add, env, purpose in arms(downs):
        lab = f'vhn-{dst}'
        assert not (C.VH / f'{lab}-spec.json').exists() and not (X.PRIVATE / 'unified-za-qa' / lab).exists() \
            and not (X.PRIVATE / 'runs' / lab).exists(), f'{lab} used'
        for a in add:
            assert (X.PRIVATE / a.split('|')[0]).is_file(), a
        assert (X.SEEDS / seed_name / 'receipt.json').is_file(), seed_name
        if dry:
            print(lab, seed_name, len(caps), 'captures', sorted(env), add)
            continue
        sp = Path(C.clone(base, dst, purpose, add=add, env=dict(env, VH_SEED=seed_name, LARECOMP_LOG_PACE=None)))
        s = json.loads(sp.read_text())
        pp = Path(s['command'][-1])
        plan = json.loads(pp.read_text())
        plan.update(input=inp, capture_frames=caps, supplied_save_seed=seed_name)
        pp.write_text(json.dumps(plan))
        print(sp.as_posix())


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['seed']:
        seed()
    elif a[:1] in (['dry'], ['make']) and len(a) >= 2:
        make(a[1], int(a[2]) if len(a) > 2 else QA_DOWNS, a[0] == 'dry')
    else:
        raise SystemExit(__doc__)
