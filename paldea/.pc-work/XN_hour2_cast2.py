"""XN round 37: xn-hour2-cast-02 = xn-hour2-cast-01 (XN_hour2_cast.py, reused unchanged) + SV 0300's students + the
Titan markers at the 0310 gate talk. Static only.
  * Titans (XD request-yard-titan-flags): SV publishes the five Titan markers at 0310 (lead ruling r37: the gate talk,
    not Clavell). Both gate rows (Nemona / Arven) set CROSSOVER_XG_PATH_{KLAWF,HIKOU,HAGANE,JIMEN,DRAGON}_DISCOVERED
    right after Arven's Titan pitch (friend_02/03), as the Gym markers follow Nemona's tip and the bases Penny's call.
    KLAWF already exists (XG seeds it); the other four are CV aliases in private/xg-flags-02-xn (XN_flags_rev.py).
  * Students: SV common_0300 main (man_a_01/02, woman_a_01/02) and always (man_b/c/d, woman_b/c) groups at SV's spots and
    yaws, cloned from TZ's own classroom student rows (npc_pld_tz_class_student_m_* / _f_*: the town student packs the
    port already loads), shown with Clavell (on PLD_TZ_HUNT, off CROSSOVER_TREASURE_HUNT_OPEN). The seven with a 0300
    line talk it (plain talk, bank pld_xnh2). Not placed: SV's 'bike' (a Cyclizar, a Pokemon placement, not a student).
  * Legend lines: not added. 0300 legend_01 is the ride legend's voice (no legend actor in SV's 0300 groups); 0310
    legend_01..03 + rival_16..19 are the ride-transformation beat (cries + reactions), not plain talk.
    XN_hour2_cast2.py                       build in memory over the simulated tz-open-06 mount + checks
    XN_hour2_cast2.py --stage               write private/xn-hour2-cast-02
    XN_hour2_cast2.py <plan> [--dry-check]  spec command (layer 'XN_hour2_cast2'; TF_GIFT_HOST like VB)
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XN_hour2_cast as H  # noqa: E402

E, U, VB = H.E, H.U, H.VB
H.STAGE = H.PRIV / 'xn-hour2-cast-02'
LAYER = {'w6c_ingredient': 'XN_hour2_cast2'}
TITANS = [f'CROSSOVER_XG_PATH_{k}_DISCOVERED' for k in ('KLAWF', 'HIKOU', 'HAGANE', 'JIMEN', 'DRAGON')]
H.NEW_FLAGS = [*H.NEW_FLAGS, *TITANS[1:]]
STUDENTS = [  # (npc, donor, spawner (24), SV xyz, SV yaw, 0300 line or None)
    ('npc_pld_xnh_st_ma01', 'npc_pld_tz_class_student_m_a', 'spawner_pld_xnh_sma01_01', (2390.2, 165.6, -1889.1), 180.0, 'man_a_01'),
    ('npc_pld_xnh_st_ma02', 'npc_pld_tz_class_student_m_b', 'spawner_pld_xnh_sma02_01', (2391.1, 165.6, -1891.1), -50.0, None),
    ('npc_pld_xnh_st_wa01', 'npc_pld_tz_class_student_f_a', 'spawner_pld_xnh_swa01_01', (2393.6, 165.6, -1885.4), -30.0, 'woman_a_01'),
    ('npc_pld_xnh_st_wa02', 'npc_pld_tz_class_student_f_b', 'spawner_pld_xnh_swa02_01', (2389.5, 165.6, -1890.6), 60.0, None),
    ('npc_pld_xnh_st_mb01', 'npc_pld_tz_class_student_m_c', 'spawner_pld_xnh_smb01_01', (2387.8, 165.6, -1878.0), 0.0, 'man_b_01'),
    ('npc_pld_xnh_st_mc01', 'npc_pld_tz_class_student_m_d', 'spawner_pld_xnh_smc01_01', (2399.0, 165.6, -1876.0), 0.0, 'man_c_01'),
    ('npc_pld_xnh_st_md01', 'npc_pld_tz_class_student_m_e', 'spawner_pld_xnh_smd01_01', (2391.0, 165.6, -1869.0), 0.0, 'man_d_01'),
    ('npc_pld_xnh_st_wb01', 'npc_pld_tz_class_student_f_c', 'spawner_pld_xnh_swb01_01', (2384.0, 165.6, -1860.0), 0.0, 'woman_b_01'),
    ('npc_pld_xnh_st_wc01', 'npc_pld_tz_class_student_f_d', 'spawner_pld_xnh_swc01_01', (2397.0, 165.6, -1852.0), 0.0, 'woman_c_01'),
]
H.CAST = [*H.CAST, *[(n, d, s, xyz, yaw, H.C0300, line is not None) for n, d, s, xyz, yaw, line in STUDENTS]]
_rows01 = H.talk_rows


def talk_rows(bank):
    rows = _rows01(bank)
    pitch = bank.msg('common_0310_friend_02', 'common_0310_friend_03')
    hits = 0
    for r in rows:
        for g in r['branches'][0]['cmds']:
            at = [i for i, c in enumerate(g) if c['code'] == 3 and pitch in c['params']]
            if at:
                g[at[0] + 1:at[0] + 1] = [E.cmd(8, f, 'TRUE') for f in TITANS]
                hits += 1
    H.require(hits == 2, f'Titan pitch found in {hits} gate rows')
    for npc, *_, line in STUDENTS:
        if line:
            rows.append(E.row(1, [npc], E.branch([E.always()],
                                                 E.cmd(3, npc, bank.name, bank.msg(f'common_0300_{line}'), '1'))))
    return rows


H.talk_rows = talk_rows
_checks01 = H.checks


def checks(out, msgs, read=None):
    import W6C_trigger as trig
    rep = _checks01(out, msgs, read)
    sets = [c['params'][0] for r in trig.rows(out[H.MAP]) for b in r['branches'] for g in b['cmds'] for c in g
            if c['code'] == 8]
    H.require(all(sets.count(f) == 2 for f in TITANS), 'Titan flags not set once per gate row')
    return dict(rep, titan_flags=len(TITANS), students=len(STUDENTS))


H.checks = checks
build, stage, mount, select = H.build, H.stage, H.mount, H.select


def main(argv):
    if not argv:
        out, msgs, _ = build()
        print(json.dumps(checks(out, msgs)))
        return 0
    if argv == ['--stage']:
        print(json.dumps(stage()))
        return 0
    plan = U.read(Path(argv[0]))
    H.require(plan['fo_host']['layers'] == LAYER, 'Unexpected layer')
    VB.preflight()
    H.require((H.STAGE / 'manifest.json').is_file(), f'{H.STAGE.name} not staged')
    if argv[1:] == ['--dry-check']:
        U.TV.SU.dry_check(plan)
        out, msgs, _ = build()
        print(H.STAGE.name, json.dumps(checks(out, msgs)))
        return 0
    host = os.environ.get('TF_GIFT_HOST', '')
    H.require(re.fullmatch(r'mh-\d{2,3}', host), 'Set TF_GIFT_HOST to the built Orb-aware host label')
    runner = U.TV.SU.mh17()
    runner.LAYERS['w6c_ingredient'].add('XN_hour2_cast2')
    runner.run.HOST_JOB, runner.run.HOST_DIR = host, 'za-' + host
    for module, env, log in ((U.TF.HOST_MODULE, U.TF.HOST_ENV, 'tf-open'), ('uy-orb', 'LARECOMP_UY_ORB', 'uy-orb')):
        runner.MODULES[module] = f'[{log}]'
        runner.run.INSTALL_LINES[module] = rf'\[{log}\] installed'
        runner.run.VALUES[env] = {'1'}
    return runner.main([str(argv[0])])


if __name__ == '__main__':
    sys.modules['XN_hour2_cast2'] = sys.modules[__name__]
    raise SystemExit(main(sys.argv[1:]))
