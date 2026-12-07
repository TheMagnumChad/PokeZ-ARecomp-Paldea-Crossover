"""XS Penny layer (XS_penny_plan.md): twin over XS_epilogue (xs-epilogue-01 queued, unchanged) with Penny's
Cassiopeia battle corrected. Stage private/xs-penny-01 on the TZ chain top (same parents as xs-epilogue-01).
  * Court: her court `bae_pld_tz_xs_penny_01` is centred on SV's sch_ground02_btpos (15.75, 0, 7.5) in p1_eh09
    (resident_btpos_0/1.trscn), not on her NPC (14.75, 0, 18.5); every other court keeps the NPC centre (W6C_build.court
    rebound for this one name). Z-A puts both sides on the court's battle_pos_group at battle start (HZ_battle_start.md:
    the player lands on the court; the trainer intro brings the opponent on), so the court centre is where they fight.
  * Lock: Penny's battle branch needs the five CROSSOVER_SV_DAN_*_CLEAR + PLD_TZ_XS_CLAVELL + FSYS_YMAP_SCENARIO_DAN_FINAL
    on and PLD_TZ_XS_PENNY off (was: xs_clavell on + xs_penny off only).
  * QA seed xs_penny: the finale's seed (five clears + xs_clavell, xs_clavell_post) also sets DAN_FINAL.
    python -B XS_penny.py --stage | --check | --verify | --specs | <plan.json> [--dry-check]
"""
import json
import os
import re
import sys
from pathlib import Path

import XS_epilogue as EP

F, U, S, E, T = EP.F, EP.U, EP.S, EP.E, EP.T
BTPOS = (15.75, 0.0, 7.5)                       # sch_ground02_btpos, room frame a_sch_ground01 = p1_eh09, yaw pi
COURT = 'bae_pld_tz_xs_penny_01'
LOCK = list(F.CLEARS) + [F.fname('xs_clavell'), F.DAN_FINAL]
LABEL = 'xs-penny-a01'

import W6C_build as B  # noqa: E402

_court = B.court


def court(name, centre):
    return _court(name, BTPOS if name == COURT else centre)


B.court = court
_rows = F.finale_rows


def finale_rows(bank, battles):
    talk, farewell = _rows(bank, battles)
    row, = [r for r in talk if r['params'] == [S.actor('xs_penny')]]
    have = {json.dumps(c, sort_keys=True) for c in row['branches'][0]['conds']}
    row['branches'][0]['conds'] += [c for c in [E.on(f) for f in LOCK] if json.dumps(c, sort_keys=True) not in have]
    return talk, farewell


_wrap_qa = F.wrap_qa


def wrap_qa(original):
    inner = _wrap_qa(original)

    def qa_variant(raw, key, locs):
        out = inner(raw, key, locs)
        if key != 'xs_penny':
            return out
        rows = T.trigger.rows(out)
        index = next(i for i, r in enumerate(rows) if r['kind'] == 1 and r['params'] == [F.QF.PK.NEMONA_PO])
        seed = rows[index]
        for group in seed['branches'][0]['cmds']:
            group[-1:-1] = [E.cmd(8, F.DAN_FINAL, 'TRUE')]
        return F._replace(out, index, seed)
    return qa_variant


F.finale_rows, F.wrap_qa = finale_rows, wrap_qa
F.STAGE = U.PRIVATE / 'xs-penny-01'
F.LAYER = EP.LAYER = LAYER = {'w6c_ingredient': 'XS_penny'}
mount, select, preflight, staged = F.mount, F.select, F.preflight, F.staged


def verify():
    """Static check of the staged layer: Penny's gate, her court centre, other courts untouched, QA seed."""
    import W4_scene_write as W
    import W6C_scene as objects
    import CE_transitions as ce
    doc = U.read(F.STAGE / 'manifest.json')
    root = F.STAGE / 'mods' / 'ek5' / 'romfs'
    trig = (root / T.B.MAP_TRIGGER).read_bytes() if (root / T.B.MAP_TRIGGER).is_file() else None
    U.require(trig is not None, 'XS penny: map trigger not staged')
    row, = [r for r in T.trigger.rows(trig) if r['kind'] == 1 and r['params'] == [S.actor('xs_penny')]]
    battle = [b for b in row['branches'] if any(c.get('code') == 23 for g in b['cmds'] for c in g)]
    U.require(len(battle) == 1, 'XS penny: one battle branch expected')
    conds = {json.dumps(c, sort_keys=True) for c in battle[0]['conds']}
    lock = {f: json.dumps(E.on(f), sort_keys=True) in conds for f in LOCK}
    U.require(all(lock.values()) and json.dumps(E.off(F.fname('xs_penny')), sort_keys=True) in conds,
              f'XS penny: lock incomplete {lock}')
    courts = {}
    for p in root.rglob('bae_pld_tz_*.trscn'):
        if p.name.startswith('bae_') and p.parent.name.endswith('_'):
            for n in ce.walk(W.parse(p.read_bytes())['objects']):
                if objects.name(n) == 'battle_pos_group':
                    courts[p.stem] = [round(v, 2) for v in objects.pose(n)[2]]
    U.require(courts.get(COURT, [None])[0::2] == [BTPOS[0], BTPOS[2]], f'XS penny: court centre {courts.get(COURT)}')
    variants = [v for v in doc['variants'] if 'xs_penny' in v]
    return {'lock': sorted(lock), 'penny_court': courts[COURT], 'other_courts': {k: v for k, v in courts.items() if k != COURT},
            'qa_variants': variants, 'members': len(doc['files'])}


def specs():
    """Proof spec (not queued): seed xs_penny (five clears, Clavell won, DAN_FINAL), talk team_0130, battle starts."""
    folder = U.TEMP / 'xs'
    U.require(not (U.RUNS / LABEL).exists() and not (U.PRIVATE / 'unified-za-qa' / LABEL).exists(), f'label used: {LABEL}')
    plan = json.loads((folder / 'xs-finale-b01.json').read_text(encoding='utf-8-sig'))
    spec = json.loads((folder / 'xs-finale-b01-spec.json').read_text(encoding='utf-8-sig'))
    seed = [tap for tap in plan['input'].split(',') if int(tap.split(':', 1)[0]) <= 3010]
    plan.update(label=LABEL, input=','.join([*seed, *(f'{f}:A:8' for f in range(9200, 13901, 70))]),
                stop_frame=14000, capture_frames=list(range(9100, 14000, 400)))
    plan['fo_host']['layers'] = LAYER
    spec.setdefault('env', {})['TZ_VARIANT'] = 'xs_penny'
    spec.update(label=LABEL, command=[*spec['command'][:2], Path(__file__).resolve().as_posix(),
                                      (folder / f'{LABEL}.json').as_posix()],
                purpose=f'Hidden muted {F.STAGE.name} QA on a private save. Seed xs_penny (five Team Star clears, Clavell '
                'won, FSYS_YMAP_SCENARIO_DAN_FINAL on) hops to the schoolyard (p1_eh09); talk Penny through team_0130 '
                '(Cassiopeia reveal) and reach her battle (Compass botan_01). PASS: lines shown, then the battle starts with '
                'both sides on the court centred at sch_ground02_btpos (15.75, 0, 7.5), not 11 m north at her NPC. Not '
                'queued. Requires the lead-assigned TF_GIFT_HOST.')
    for path, doc in ((folder / f'{LABEL}.json', plan), (folder / f'{LABEL}-spec.json', spec)):
        path.write_text(json.dumps(doc, indent=1) + '\n', encoding='utf-8')
    return folder / f'{LABEL}-spec.json'


def main(argv):
    if argv == ['--verify']:
        print(json.dumps(verify()))
        return 0
    if argv == ['--specs']:
        print(specs())
        return 0
    if argv in (['--stage'], ['--check']) or argv[1:] == ['--dry-check']:
        return F.main(argv)
    U.require(len(argv) == 1 and not argv[0].startswith('--'), 'Expected --stage | --check | <plan.json> [--dry-check]')
    plan = U.read(F.Path(argv[0]))
    U.require(plan['fo_host']['layers'] == LAYER, 'Unexpected XS layer')
    preflight()
    host = os.environ.get('TF_GIFT_HOST', '')
    U.require(re.fullmatch(r'mh-\d{2,3}', host), 'Set TF_GIFT_HOST to the built Orb-aware host label')
    runner = U.TV.SU.mh17()
    runner.LAYERS['w6c_ingredient'].add('XS_penny')
    runner.run.HOST_JOB, runner.run.HOST_DIR = host, 'za-' + host
    for module, env, log in ((U.TF.HOST_MODULE, U.TF.HOST_ENV, 'tf-open'), ('uy-orb', 'LARECOMP_UY_ORB', 'uy-orb')):
        runner.MODULES[module] = f'[{log}]'
        runner.run.INSTALL_LINES[module] = rf'\[{log}\] installed'
        runner.run.VALUES[env] = {'1'}
    return runner.main([argv[0]])


if __name__ == '__main__':
    sys.modules['XS_penny'] = sys.modules[__name__]
    raise SystemExit(main(sys.argv[1:]))
