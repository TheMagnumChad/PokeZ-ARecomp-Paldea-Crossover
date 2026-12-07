"""Run one isolated mh-47 shard transaction or its fresh Continue witness."""
import hashlib
import json
from pathlib import Path
import re
import shutil
from struct import unpack_from
import sys

sys.dont_write_bytecode = True
import KP_chef as chef
import KP_run
import W9T_tera_save as tera

PAY = 'sb-tera-pay-01'
SEED = 'lumiose-open-01'
PRIVATE = chef.PRIVATE / 'chatgpt/SB/qa'
TARGET = 99
LAYER = 'sb_shard_ingredient'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return tera.parse(path.read_text(encoding='ascii'))


def require(condition, why):
    if not condition:
        raise ValueError(why)


def mount(value, data):
    """Mount only the shard table, names and icons from the sealed RS overlay."""
    import RS_raid_shards as raid

    manifest_path = raid.OUT / raid.MANIFEST
    require(value == digest(manifest_path), 'RS shard manifest changed')
    manifest = json.loads(manifest_path.read_bytes())
    files = {}
    for name, raw in raid.den.verified_files(raid.OUT, manifest):
        if name in (raid.EVENT, raid.RESULT):
            continue
        target = data / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
        files[name] = manifest['files'][name]['sha256']
    require(raid.den.PREFIX + raid.bi.ZA_ITEMS in files, 'RS item table missing')
    return {'files': files, 'rs_manifest_sha256': value}


def run_plan(path):
    from NE_seed import bag
    from za_academy_area_registry import save_context

    runner = KP_run.configure()
    runner.HOST_DIR, runner.HOST_JOB = 'za-mh-47', 'mh-47'
    runner.EXTRA_LAYERS[LAYER] = 'SB_run'
    require(runner.host_pin() is not None, 'Build and smoke mh-47 before running SB')
    plan = json.loads(path.read_text(encoding='utf-8'))
    label = plan['label']
    require(re.fullmatch(r'sb-tera-(pay|short|continue)-\d{2}', label), 'Invalid SB run label')
    case = label.split('-')[2]
    supplied = case != 'continue'
    if supplied:
        require(plan['supplied_save_seed'] == SEED, 'Expected the private Lumiose seed')
        seed_run = runner.QA / '_supplied-saves' / SEED
    else:
        require(plan.pop('sb_previous_run') == PAY, 'Continue must seed from the paid run')
        plan['qa_save_seed'] = PAY
        seed_run = runner.QA / PAY
        require((PRIVATE / PAY / 'verified.json').is_file(), 'Verified paid run is required before Continue')

    work = PRIVATE / label
    work.mkdir(parents=True)
    companion = work / 'tera.w9t'
    seed_main = seed_run / 'save/save_0/main'
    initial_digest = digest(seed_main)
    if supplied:
        tera.enroll(seed_main, companion, orb=True)
    else:
        shutil.copyfile(PRIVATE / PAY / companion.name, companion)
    initial = read(companion)
    require(initial['main'] == initial_digest, 'The selected companion is bound to another save')
    raw_seed = seed_main.read_bytes()
    _, _, contract, authenticate = save_context()
    require(authenticate(raw_seed[:-32]) == raw_seed[-32:], 'Seed main failed authentication')
    party_prefix = dict(tera.party_slots(raw_seed))[0]
    identity = tera.identity(party_prefix)[:3]
    mon, = [m for m in initial['mons'] if (m['ec'], m['tid'], m['pid']) == identity]
    require((mon['over'] == TARGET) == (case == 'continue') and mon['orig'] != TARGET,
            'Unexpected initial Tera Type in slot 0')
    item = chef.za_items()[TARGET]
    seed_count, = unpack_from('<I', bag(raw_seed, contract), item * 16 + 4)
    ident = ':'.join(f'{mon[k]:08x}' for k in ('ec', 'tid', 'pid'))
    amount = {'pay': 51, 'short': 49, 'continue': 0}[case]
    require(seed_count == 1 if case == 'continue' else seed_count <= amount, 'Unexpected seed shard count')
    suffix = 'probe' if case == 'continue' else 'exact'
    request = f'{item}:{amount}:{ident}:{TARGET}:{suffix}'
    env = {
        'LARECOMP_KP_TERA': 'qa',
        'LARECOMP_KP_TERA_FILE': companion.as_posix(),
        'LARECOMP_KP_TERA_MAIN': initial_digest,
        'LARECOMP_KP_TERA_QA': request,
    }
    plan['kp_host'] = {'module': 'kp-tera', 'env': env}
    native_plan = work / 'native.json'
    native_plan.write_text(json.dumps(plan, indent=2) + '\n', encoding='utf-8')
    module, env, prefix = runner.module_of(plan)
    status = runner.runner(env)['main'](native_plan)
    if status:
        return status
    runner.log_checks(module, env, prefix, label)

    out = runner.QA / label
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace').splitlines()
    current = read(companion)
    save = out / 'save/save_0/main'
    raw_save = save.read_bytes()
    require(not save.with_suffix('.kpx').exists(), 'The debit journal is still pending')
    require(authenticate(raw_save[:-32]) == raw_save[-32:], 'Output main failed authentication')
    require(tera.identity(dict(tera.party_slots(raw_save))[0])[:3] == identity, 'Slot 0 identity changed')
    before_effective = mon['over'] if mon['over'] is not None else mon['orig']
    witnesses = [line for line in log if line.startswith(('[kp-tera] sb-change ', '[kp-tera] sb-probe '))]
    if case == 'continue':
        expected = [f'[kp-tera] sb-probe gem={TARGET} item={item} bag=1 effective={TARGET} gen={initial["gen"]}']
        require(current == initial and digest(save) == initial_digest, 'Read-only Continue changed its fixture')
    else:
        paid = case == 'pay'
        rc, after, effective = (0, 1, TARGET) if paid else (-2, 49, before_effective)
        expected = [f'[kp-tera] sb-change rc={rc} gem={TARGET} item={item} before={amount} '
                    f'after={after} effective={effective} gen={initial["gen"]}']
        if paid:
            new_digest = digest(save)
            saved_count, = unpack_from('<I', bag(raw_save, contract), item * 16 + 4)
            require(saved_count == 1, 'Authenticated Save did not persist one Stellar Shard')
            changed_mon = {**mon, 'over': TARGET}
            mons = [changed_mon if m == mon else m for m in initial['mons']]
            require(new_digest != initial_digest and current == {
                **initial, 'gen': initial['gen'] + 1, 'prev': initial_digest, 'main': new_digest, 'mons': mons,
            }, 'Native Save did not publish the changed slot paired to the new main')
            require(any(line.startswith('[kp-tera] save bound ') for line in log), 'Missing native save binding')
        else:
            require(current == initial, 'Refused change mutated the companion')
            require(not any(line.startswith('[kp-tera] change ') for line in log), 'Refused request logged a debit')
    require(witnesses == expected, 'Missing or incorrect native bag/type witness')
    (work / 'verified.json').write_text(json.dumps({'label': label, 'witness': witnesses}) + '\n', encoding='utf-8')
    print(witnesses[0])
    return 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: SB_run.py <plan.json>')
    raise SystemExit(run_plan(Path(sys.argv[1])))
