"""XS finale twin: XS_finale (frozen, queued as xs-finale-a01) with Clive's five base-exit spots taken from SV.

Each spot is where SV's ajito_<crew>_040 script walks Clive (nelke) before he talks (SI ev-ajito_<crew>_040.txt walk
call), facing the player's spot in that scene; Y is snapped with XU_ground (mounted Paldea colliders) from the
ajito_<crew>_040_main scene height. Everything else is XS_finale unchanged. Stage: private/xs-finale-02.

    python -B XS_finale_b.py --stage | --check | <plan.json> [--dry-check]
"""
import math
import os
import re
import sys

import XS_finale as F
import XU_ground

# crew: (Clive walk target x, z, SV scene Y, face-toward x, z, source)
SV_CLIVE = {
    'aku': (1497.69, -2553.32, 201.89, None, None, 'ajito_aku_040 set-position, yaw -174.3 (round 2)'),
    'honoo': (3571.6, -1974.02, 100.32, 3570.71, -1971.43, 'ev-ajito_honoo_040 pc958 walk; player pc779'),
    'doku': (3121.27, -3200.79, 136.58, 3120.64, -3199.76, 'ev-ajito_doku_040 pc762 walk; 040 player'),
    'fairy': (2225.42, -4803.23, 30.37, 2227.33, -4804.54, 'ev-ajito_fairy_040 pc1245 walk; 040 player'),
    'kakutou': (4476.03, -3649.85, 307.21, 4477.45, -3650.06, 'ev-ajito_kakutou_040 pc872 walk; player set'),
}


def clive_spot(crew):
    x, z, sv_y, fx, fz, _ = SV_CLIVE[crew]
    yaw = math.radians(-174.3) if fx is None else math.atan2(fx - x, fz - z)
    y, status = XU_ground.snap(x, z, sv_y)
    F.U.require(status == 'collider', f'XS no collider under Clive at {crew}: {status}')
    return F.S.WORLD, (round(x, 3), round(y, 3), round(z, 3)), yaw, F.CLIVE_T


import XS_cass as C

_rows, _post = F.finale_rows, F.post


def finale_rows(bank, battles):
    """Also register Cassiopeia's call text (XS_cass beats on the boss result rows speak these keys)."""
    for labels in C.all_lines():
        F.U.require(bank.msg(*labels) == C.key(labels), 'XS_cass key rule differs from TZ Bank.msg')
    return _rows(bank, battles)


def post(mods):
    """Also register the five LP flags in the stage's flag table (UR's ledger reads them by name)."""
    _post(mods)
    files, flags = mods['ek5'], F.T.B.L['flags']
    files[flags] = F.T._append_flags(files[flags], list(C.LP_FLAGS.values()), F.trainers.read_za(), 2048)


def rush_flags():
    """UT's four barrage flags per base (Segin + XS_bases): the TZ chain's table wins the mount over the release's."""
    return [f'{p}_UT_{b.upper()}_RUSH_{s}' for b in ('segin', 'schedar', 'navi', 'ruchbah', 'caph')
            for p, s in (('FEVT', 'ACTIVE'), ('FEVT', 'CLEAR'), ('FSYS', 'HOST'), ('FSYS', 'LIVE'))]


def post2(mods):
    post(mods)
    files, flags = mods['ek5'], F.T.B.L['flags']
    files[flags] = F.T._append_flags(files[flags], rush_flags(), F.trainers.read_za(), 2048)


_build = F.build
MAP = 'ik_event/bin/trigger/map/trigger_map_t2.bin'


def guard(raw):
    """XS_starfall_flags.reveal_guard on this stage's own map (XG37 insertion + 32-way clear guard)."""
    import XS_starfall_flags as XF
    from UT_team_star import replace_rows
    anchor, additions = XF.xg_reveal()
    rows = F.T.trigger.rows(raw)
    new = XF.reveal_guard(rows, anchor, additions)
    out = replace_rows(raw, {i: r for i, r in enumerate(new) if r != rows[i]})
    F.U.require(F.T.trigger.rows(out) == new, 'XS guarded map readback')
    return out


def build():
    """The composition rule's map half: the top stage of the TZ chain ships the only trigger_map_t2, guarded."""
    mods, variants, report = _build()
    hits = []

    def walk(tree, path):
        for k, v in tree.items():
            if isinstance(v, dict):
                walk(v, path + (k,))
            elif isinstance(v, (bytes, bytearray)) and str(k).endswith(MAP):
                tree[k] = guard(bytes(v))
                hits.append('/'.join(path + (k,)))
    walk(mods, ())
    walk(variants, ('variants',))
    F.U.require(hits, 'XS: no trigger_map_t2 to guard')
    report['xs']['reveal_guard'] = hits
    return mods, variants, report


F.clive_spot, F.finale_rows, F.post, F.build = clive_spot, finale_rows, post2, build
F.STAGE = F.U.PRIVATE / 'xs-finale-02'
F.LAYER = LAYER = {'w6c_ingredient': 'XS_finale_b'}
mount, select, preflight, staged = F.mount, F.select, F.preflight, F.staged


def main(argv):
    if argv and argv[0].startswith('--') and argv not in (['--stage'], ['--check']):
        raise SystemExit('Expected --stage | --check | <plan.json> [--dry-check]')
    if argv in (['--stage'], ['--check']) or argv[1:] == ['--dry-check']:
        return F.main(argv)
    plan = F.U.read(F.Path(argv[0]))
    F.U.require(plan['fo_host']['layers'] == LAYER, 'Unexpected XS layer')
    preflight()
    host = os.environ.get('TF_GIFT_HOST', '')
    F.U.require(re.fullmatch(r'mh-\d{2,3}', host), 'Set TF_GIFT_HOST to the built Orb-aware host label')
    runner = F.U.TV.SU.mh17()
    runner.LAYERS['w6c_ingredient'].add('XS_finale_b')
    runner.run.HOST_JOB, runner.run.HOST_DIR = host, 'za-' + host
    for module, env, log in ((F.U.TF.HOST_MODULE, F.U.TF.HOST_ENV, 'tf-open'), ('uy-orb', 'LARECOMP_UY_ORB', 'uy-orb')):
        runner.MODULES[module] = f'[{log}]'
        runner.run.INSTALL_LINES[module] = rf'\[{log}\] installed'
        runner.run.VALUES[env] = {'1'}
    return runner.main([argv[0]])


if __name__ == '__main__':
    sys.modules['XS_finale_b'] = sys.modules[__name__]
    assert all(abs(F.locations()[f'xs_clive_{c}'][1][0] - SV_CLIVE[c][0]) < 1e-3 for c in SV_CLIVE)
    raise SystemExit(main(sys.argv[1:]))
