"""Stage the Treasure Hunt cutscene d060 and the Los Platos LP/material grant points over the retained TZ stage.

Claude child UK, 2026-12-02. Static only. `private/tz-open-02` is a delta over `private/tz-open-01` (TZ_open.py): TZ's own
builder is re-run with two row edits and only the members that differ from tz-open-01 are kept, plus the d060 demo stage
(`private/UK/stage/uk-demo-01`, UK_demo.py) and, at mount, the W24 packs of the 32 characters in the demo.

Edits to TZ's rows (everything else is TZ's, unchanged):
  * yard row (0290): the 18 talk lines `common_0290_head_teacher_01..18` become one `DemoPlay svd060b`. SV's event has no text of
    its own: the speech is the 18 message windows inside d060 (PLAY_DEMO('d060') at pc38 after the BlackFade at pc29).
    TZ's bank gets the 18 single-label keys the demo's windows read (MsgName pld_tz, MsgLabel msg_pld_tz_<label>).
  * Los Platos row (0210): SV's script gives 5000 LP (ADD_MONEY kind 1) after the notification effects and before rival_11,
    and Mankey Fur, Ralts Dust and Wooper Slime x10 each (ADD_ITEM 1960/1995/2159) right before system_01. The row sets
    PLD_TZ_LP_0210 at the LP point and PLD_TZ_MAT_0210 at the material point. With UK_GRANTS=host (build time) it also
    issues the material grants as `ITEMID_<name>` x10 field-item commands (code 25, as TZ's gate gives Revive); that needs
    the TF_grant resolver extension and the UK_items W19 rows (UK_merge.md in JN_house_hang.md "## UK"). Default `flags`:
    safe on every host, nothing is granted until a module reads the flags.

usage: UK_open.py --stage | --check | --specs | <plan.json> [--dry-check]   (env TZ_VARIANT selects TZ's QA seed)
"""
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import TZ_open as T
import TZ_story as S
import UK_demo as D

E, QF, TV, TF = T.E, T.QF, T.TV, T.TF
PRIVATE, TEMP, RUNS = T.PRIVATE, T.TEMP, T.RUNS
HERE = Path(__file__).resolve().parent
LAYER = {'w6c_ingredient': 'UK_open'}
GRANTS = os.environ.get('UK_GRANTS', 'flags')
MATERIAL_GRANTS = True
STAGE, BASE = PRIVATE / ('tz-open-03-ur' if GRANTS == 'host' else 'tz-open-02'), T.STAGE
FLAG_LP, FLAG_MAT = 'lp_0210', 'mat_0210'
LP_0210 = 5000
MATERIALS = (('ITEMID_SOZAI05', 1960, 'Mankey Fur'), ('ITEMID_SOZAI40', 1995, 'Ralts Dust'),
             ('ITEMID_SOZAI204', 2159, 'Wooper Slime'))     # SV's own ItemID symbols (itemdata_array enum)
MAT_COUNT = 10
HEAD = tuple(f'common_0290_head_teacher_{i:02}' for i in range(1, 19))
DEMO_ID = D.SU.demo_id(D.DEMO, D.ED)
SPECS = ('hunt', 'platos')


def require(ok, message):
    if not ok:
        raise ValueError(f'UK: {message}')


def seal(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


# ------------------------------------------------------------------ row edits (applied while TZ builds its talk rows)
def edit_rows(rows, bank):
    """TZ's talk rows before wrap_prebattle: yard -> DemoPlay, platos -> grant flags."""
    hit = set()
    for row in rows:
        who = row.get('params')
        if who == [S.actor('yard')]:
            for branch in row['branches']:
                for group in branch['cmds']:
                    at = [i for i, c in enumerate(group) if c['code'] == 3 and c['params'][2].startswith('msg_pld_tz_' + HEAD[0] + '__p')]
                    if at:
                        require(len(at) == 1, 'yard speech command is not unique')
                        group[at[0]] = E.cmd(22, 'DemoPlay', DEMO_ID)
                        hit.add('yard')
        elif who == [S.actor('platos')]:
            for branch in row['branches']:
                for group in branch['cmds']:
                    for i in range(len(group) - 1, -1, -1):
                        c = group[i]
                        if c['code'] != 3:
                            continue
                        key = c['params'][2]
                        if key.startswith('msg_pld_tz_common_0210_system_01'):
                            if MATERIAL_GRANTS:
                                extra = [E.setflag(S.flag(FLAG_MAT))]
                                if GRANTS == 'host':
                                    extra += [E.cmd(25, symbol, str(MAT_COUNT)) for symbol, _, _ in MATERIALS]
                                group[i:i] = extra
                            else:
                                del group[i]
                            hit.add('mat')
                        elif key.startswith('msg_pld_tz_common_0210_rival_10'):
                            if not MATERIAL_GRANTS:
                                c['params'][2] = bank.msg('common_0210_rival_10')
                            group[i:i] = [E.setflag(S.flag(FLAG_LP))]
                            hit.add('lp')
    return hit


def patched_rows(original):
    def rows(bank, battles, links):
        for label in HEAD:
            bank.msg(label)                      # single-label keys read by d060's message windows
        wrap = E.w.wrap_prebattle
        seen = set()

        def hook(items):
            seen.update(edit_rows(items, bank))
            return wrap(items)

        E.w.wrap_prebattle = hook
        try:
            result = original(bank, battles, links)
        finally:
            E.w.wrap_prebattle = wrap
        require(seen == {'yard', 'lp', 'mat'}, f'TZ rows not found: {sorted({"yard", "lp", "mat"} - seen)}')
        return result

    return rows


# ------------------------------------------------------------------ stage
def build():
    saved = S.rows, S.FLAG_KEYS
    S.rows = patched_rows(S.rows)
    S.FLAG_KEYS = S.FLAG_KEYS + ((FLAG_LP, FLAG_MAT) if MATERIAL_GRANTS else (FLAG_LP,))
    try:
        mods, variants, report = T.build()
    finally:
        S.rows, S.FLAG_KEYS = saved
    demo = D.load(D.LABEL)
    taken = {p for layer in mods.values() for p in layer}
    clash = sorted(p for p in demo if p in taken)
    require(not clash, f'demo paths provided by another layer: {clash[:4]}')
    mods.setdefault('ek5', {}).update(demo)
    report['uk'] = {'base': BASE.name, 'demo_stage': D.LABEL, 'trigger': ['DemoPlay', DEMO_ID],
                    'demo_manifest_sha256': seal(D.PRIVATE / 'stage' / D.LABEL / 'manifest.json'),
                    'grants': GRANTS, 'lp': {'flag': 'PLD_TZ_' + FLAG_LP.upper(), 'amount': LP_0210, 'sv': 'ADD_MONEY(1, 5000) common_0210 pc692'},
                    'materials': {'flag': 'PLD_TZ_' + FLAG_MAT.upper(), 'count': MAT_COUNT, 'items': [[s, i, n] for s, i, n in MATERIALS],
                                  'sv': 'ADD_ITEM x3 common_0210 pc743-753'},
                    'cast': sorted({v['pack'] for v in D.report_of()['cast'].values()}), 'native_verified': False}
    if not MATERIAL_GRANTS:
        del report['uk']['materials']
    report['base_sha256'] = seal(BASE / 'manifest.json')
    return mods, variants, report


def delta(mods, variants):
    base = read(BASE / 'manifest.json')
    members = {k: v for k, v in QF._manifest(mods).items() if base['files'].get(k) != v}
    changed = {}
    for variant, tree in variants.items():
        for k, v in QF._manifest(tree).items():
            if base['variants'].get(f'{variant}/{k}') != v:
                changed[f'{variant}/{k}'] = v
    return members, changed


def publish(check=False):
    mods, variants, report = build()
    members, variant_members = delta(mods, variants)
    doc = {'kind': 'uk_opening', 'files': members, 'variants': variant_members, 'report': report, 'native_verified': False}
    if check:
        require(read(STAGE / 'manifest.json') == doc, 'UK stage manifest differs from rebuild')
        for key, stamp in members.items():
            mod, rel = key.split('/', 1)
            require(seal(QF._target(STAGE, mod, rel)) == stamp['sha256'], f'UK member changed: {key}')
        for key, stamp in variant_members.items():
            variant, mod, rel = key.split('/', 2)
            require(seal(QF._target(STAGE / 'variants' / variant, mod, rel)) == stamp['sha256'], f'UK variant changed: {key}')
        return doc
    require(not STAGE.exists(), f'UK stage already exists: {STAGE.name}')
    for root, tree in [(STAGE, mods), *((STAGE / 'variants' / key, tree) for key, tree in variants.items())]:
        for mod, files in tree.items():
            for rel, body in files.items():
                key = f'{mod}/{rel}'
                if root == STAGE and key not in members:
                    continue
                if root != STAGE and f'{root.name}/{key}' not in variant_members:
                    continue
                target = QF._target(root, mod, rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(body)
    (STAGE / 'manifest.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    return doc


# ------------------------------------------------------------------ W24 cast of the demo (installed at mount)
def cast_files():
    """{member: (source, stamp)} of every W24 pack the demo's 32 masters use (a race overlay layers over its base pack)."""
    out = {}
    for entry in D.report_of()['cast'].values():
        if 'chain' not in entry:
            continue                                      # Nemona: PK's tr4003 pack is already in the chain
        layered = {}
        for key in entry['chain']:                        # base first: the overlay wins inside one character
            doc = read(D.W24 / key / 'pack-manifest.json')
            for rel, stamp in doc['files'].items():
                layered[rel] = (D.W24 / key / 'romfs' / rel, stamp)
        for rel, item in layered.items():
            require(out.setdefault(rel, item)[1]['sha256'] == item[1]['sha256'], f'UK cast collision: {rel}')
    return out


def cast_checked():
    for rel, (src, stamp) in cast_files().items():
        raw = QF.long(src).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == stamp['sha256'], f'UK cast source changed: {rel}')
        yield rel, raw


# ------------------------------------------------------------------ preflight / mount
def preflight():
    """Everything the mount needs, checked before anything is written (ST convention). Includes TZ's own preflight."""
    from ST_open_preflight import _require_file, _stage_members

    tz = T.preflight()
    doc = _stage_members(STAGE, QF.long, T.VARIANT)
    require(doc['report']['base_sha256'] == seal(BASE / 'manifest.json'), 'TZ stage changed after UK staged')
    dm = D.PRIVATE / 'stage' / D.LABEL / 'manifest.json'
    _require_file(dm, QF.long)
    require(doc['report']['uk']['demo_manifest_sha256'] == seal(dm), 'UK demo stage changed after UK staged')
    for rel in D.load(D.LABEL):
        _require_file(D.PRIVATE / 'stage' / D.LABEL / 'romfs' / rel, QF.long)
    for rel, (src, _) in cast_files().items():
        _require_file(src, QF.long)
    return doc if tz else doc


def staged(doc):
    files = dict(doc['files'])
    if T.VARIANT:
        prefix = T.VARIANT + '/'
        files.update({key[len(prefix):]: stamp for key, stamp in doc['variants'].items() if key.startswith(prefix)})
    for key, stamp in files.items():
        mod, member = key.split('/', 1)
        root = STAGE / 'variants' / T.VARIANT if T.VARIANT and T.VARIANT + '/' + key in doc['variants'] else STAGE
        src = QF._target(root, mod, member)
        require(seal(src) == stamp['sha256'], f'UK staged file changed: {key}')
        yield mod, member, src


def mount(value, data):
    from W9X_titan import private_write

    doc = preflight()
    materials = None
    if GRANTS == 'host':
        from UR_materials import checked

        materials = checked()
    report = T.mount(value, data)                  # tz-open-01 and everything under it
    data = Path(data)
    for mod, member, src in staged(doc):           # then UK's changed rows, the demo (incl. the superset DEMO.bnk)
        private_write(QF._target(data, mod, member), src.read_bytes())
    for rel, raw in cast_checked():
        target = QF._target(data, 'ek5', rel)
        if target.is_file():
            require(target.read_bytes() == raw, f'UK cast collided with an active member: {rel}')
        else:
            private_write(target, raw)
    if materials is not None:
        from UR_materials import mount as mount_materials

        report['ur_materials'] = mount_materials(data, materials)
    return dict(report, uk=STAGE.name, uk_demo=D.LABEL, uk_grants=doc['report']['uk']['grants'])


select = T.select


# ------------------------------------------------------------------ specs
def specs():
    folder = TEMP / 'uk'
    folder.mkdir(exist_ok=True)
    paths = []
    caps = {'hunt': [13700, 14100, 14400, 14700, 15000, 15400, 15800, 16200, 16600, 17100],
            'platos': [13100, 13700, 14100, 14400, 14700, 15000, 15400, 15800, 16200, 17100]}
    what = {'hunt': ('Seeded in the school yard after the dorm night: talk to Clavell. Expect the BlackFade, the d060 demo '
                     '(SV cameras c01..c16, Clavell, Nemona, Mr. Jacq, Rika, Saguaro, Hassel, Arven and 25 students on '
                     'Z-A models, Hariyama), the 18 speech windows (A taps), PLAY_D060 sounds. The runner caps stop_frame '
                     'at 17200, so only the first ~3000 of the 5082 demo frames are visible: raise the cap to >= 19300 to '
                     'see the end and the hop to the school map.'),
            'platos': ('Seeded at Los Platos: Nemona lines, then the LP and material points. Expect PLD_TZ_LP_0210 before '
                       'rival_11 and PLD_TZ_MAT_0210 before system_01 in the flag trace; no item appears unless the '
                       'grant host is built with UK_GRANTS=host.')}
    for key in SPECS:
        label = f'uk-{key}-a01'
        require(not (RUNS / label).exists() and not (PRIVATE / 'unified-za-qa' / label).exists(),
                f'UK QA label already used: {label}')
        plan = read(TEMP / 'tz' / f'tz-{key}-a01.json')
        spec = read(TEMP / 'tz' / f'tz-{key}-a01-spec.json')
        plan = dict(plan, label=label, capture_frames=caps[key], fo_host=dict(plan['fo_host'], layers=LAYER))
        pp, sp = folder / (label + '.json'), folder / (label + '-spec.json')
        command = [*spec['command'][:2], (HERE / 'UK_open.py').as_posix(), pp.as_posix()]
        env = dict(spec['env'], TZ_VARIANT=key)
        purpose = (f'Hidden muted UK QA on a private save, {STAGE.name}, seed {key}. {what[key]} '
                   'Requires the lead-assigned TF_GIFT_HOST. See JN_house_hang.md "## UK".')
        pp.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
        sp.write_text(json.dumps(dict(spec, label=label, env=env, purpose=purpose, command=command), indent=1) + '\n',
                      encoding='utf-8')
        paths.append(sp.as_posix())
    (TEMP / 'uk-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')
    return len(paths)


def main(argv):
    if argv in (['--stage'], ['--check']):
        doc = publish(check=argv == ['--check'])
        print(STAGE.name, len(doc['files']), 'members', len(doc['variants']), 'variants')
        return 0
    if argv == ['--specs']:
        print(specs(), 'fresh UK specs')
        return 0
    require(len(argv) in (1, 2) and argv[1:] in ([], ['--dry-check']), 'Expected <plan.json> [--dry-check]')
    path = Path(argv[0])
    plan = read(path)
    require(plan['fo_host']['layers'] == LAYER, 'Unexpected UK plan layer')
    doc = preflight()                                          # early: before the runner touches anything
    if argv[1:] == ['--dry-check']:
        if GRANTS == 'host':
            from UR_materials import checked

            checked()
        report = TV.SU.dry_check(plan)
        print(json.dumps({'stage': STAGE.name, 'tv': report['qf'], 'variant': T.VARIANT,
                          'members': sum(1 for _ in staged(doc)), 'demo_files': len(D.load(D.LABEL)),
                          'cast_files': len(cast_files()), 'grants': doc['report']['uk']['grants'], 'native': False}))
        return 0
    host = os.environ.get('TF_GIFT_HOST', '')
    require(re.fullmatch(r'mh-\d{2,3}', host), 'Set TF_GIFT_HOST to the lead-assigned gift resolver label')
    runner = TV.SU.mh17()
    runner.LAYERS['w6c_ingredient'] |= {'UK_open'}
    runner.MODULES[TF.HOST_MODULE] = '[tf-open]'
    runner.run.HOST_JOB, runner.run.HOST_DIR = host, 'za-' + host
    runner.run.INSTALL_LINES[TF.HOST_MODULE] = r'\[tf-open\] installed'
    runner.run.VALUES[TF.HOST_ENV] = {'1'}
    runner.MODULES['ur-lp'] = '[lp]'
    runner.run.INSTALL_LINES['ur-lp'] = r'\[lp\] installed'
    runner.run.VALUES['LARECOMP_UR_LP'] = {'1'}
    return runner.main([str(path)])


if __name__ == '__main__':
    sys.modules['UK_open'] = sys.modules[__name__]
    raise SystemExit(main(sys.argv[1:]))
