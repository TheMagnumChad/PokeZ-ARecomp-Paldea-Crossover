"""RO Noibat raid admission, win/save, and fresh Continue on mh-33."""

import argparse
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import pack, unpack_from
from tempfile import TemporaryDirectory
from unittest.mock import patch

import GI2_raid_run as raid
import GS_raid as result
import MU_gi2_raid_run as overlay


VARIANT = 'noibat-raid-ro-01'
KIND = {
    **raid.KINDS['a'],
    'job': 'mh-33',
    'smoke': 'mh-smk-cont-34',
    'env': {'LARECOMP_CV_SIDECAR': '1', 'LARECOMP_RAID_RULES': '1', 'LARECOMP_RAID_DEN': '1'},
    'markers': ('[cv-sidecar]', '[raid-rules]', '[raid-den]'),
}
HOST = {'job': KIND['job'], 'env': KIND['env']}
SUPPLIED = raid.QA / '_supplied-saves'
SOURCE_SEED = 'lumiose-open-01'
WIN_SEED = 'ro-raid-rewards-01'
INSTALL = (r'\[raid-rules\] installed 1 mode=apply hooks=4/4 bosses=62 extras=188 '
           r'cheers=3/3x10000ms hud=observe pinned=hp0,dmg0,stat0,exit0')
ARM = r'\[raid-rules\] arm boss=8 stars=3 limit=450s shield=0/0% extras=1'
START = r'\[raid-rules\] start boss=8 limit=450s load=[01] frame=\d+'
TICK = r'\[raid-rules\] tick boss=8 remaining=[1-9]\d{0,2}s shield=0 cheers=[0-3]'
CHEER = r'\[raid-rules\] cheer go-all-out used=1/3 x1\.5 heal=0% cure=0 until=\+30000ms applied=0'
WIN = r'\[raid-rules\] won boss=8 stars=3 elapsed=\d+ms cheers=0 shield=0 frame=\d+'
# The cv0014 command-25 row in fidelity-02, resolved against the stock ItemID enum.
REWARDS = {86: 4, 570: 4, 1125: 1, 1126: 4}
NORMAL_SHARD = 2690
SHARD_COUNT = 2


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def producer_spec(plan, cwd):
    """Resolve the matching RO win spec even before its private save exists."""
    seed = plan['qa_save_seed']
    config = plan['ro_raid']
    name = config['save_spec']
    prefix = 'RS' if 'shards_manifest_sha256' in config else 'RO'
    raid.require(name == f'{prefix}_{seed}-spec.json', 'Continue must name its matching win spec')
    path = cwd / name
    spec = read(path)
    command = spec['command']
    raid.require(Path(command[-2]).name == 'RO_raid_run.py' and len(command) == 4
                 and spec['label'] == f'paldea-unified-za-{seed}', 'Wrong RO win command')
    producer_path = Path(command[-1])
    raid.require(producer_path.name == f'{prefix}_{seed}.json', 'Wrong RO win plan path')
    producer = read(path.parent / producer_path)
    expected = {**config, 'leg': 'win'}
    del expected['save_spec']
    raid.require(producer['label'] == seed and producer['host'] == HOST
                 and producer[raid.LAYER] == plan[raid.LAYER]
                 and producer['ro_raid'] == expected
                 and producer['supplied_save_seed'] == WIN_SEED
                 and 'qa_save_seed' not in producer, 'Wrong RO win plan')
    return path


def ordered(log, *patterns):
    offset = 0
    for pattern in patterns:
        hit = re.compile(r'^' + pattern + r'$', re.M).search(log, offset)
        raid.require(hit is not None, f'Missing or out-of-order RO evidence: {pattern}')
        offset = hit.end()


def stage_win_seed():
    from AS_run_w18_mega import read_source
    from NE_seed import bag, payload_offset, RECORD, save_context

    original = read_source()
    _, _, contract, authenticate = save_context()
    raid.require(authenticate(original[:-32]) == original[-32:], 'Original seed authentication failed')
    before = bag(original, contract)
    after = bytearray(before)
    for item, granted in REWARDS.items():
        offset = item * RECORD + 4
        count, = unpack_from('<I', before, offset)
        after[offset:offset + 4] = pack('<I', min(count, 999 - granted))
    start = payload_offset(original, contract)
    end = start + len(before)
    encoded = bytes(a ^ b ^ c for a, b, c in zip(original[start:end], before, after, strict=True))
    body = original[:start] + encoded + original[end:-32]
    edited = body + authenticate(body)
    raid.require(bag(edited, contract) == after, 'RO reward seed readback differs')
    receipt = read(SUPPLIED / SOURCE_SEED / 'receipt.json')
    receipt.update(derived_from=SOURCE_SEED, fixture='RO reward stack headroom',
                   main_sha256=sha256(edited).hexdigest())
    dest = SUPPLIED / WIN_SEED
    if dest.exists():
        raid.require((dest / 'save/save_0/main').read_bytes() == edited and read(dest / 'receipt.json') == receipt,
                     'Existing RO reward seed differs')
    else:
        with TemporaryDirectory(dir=SUPPLIED) as tmp:
            root = Path(tmp) / WIN_SEED
            main = root / 'save/save_0/main'
            main.parent.mkdir(parents=True)
            main.write_bytes(edited)
            (root / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
            root.rename(dest)
    print(f'Authenticated private reward seed: {WIN_SEED}')


def verify_bag(out, *, continued_from=None, require_shards=False):
    from NE_seed import bag, RECORD, save_context

    _, _, contract, authenticate = save_context()

    def counts(root):
        raw = (root / 'save/save_0/main').read_bytes()
        raid.require(authenticate(raw[:-32]) == raw[-32:], 'Raid inventory save authentication failed')
        payload = bag(raw, contract)
        return {item: unpack_from('<I', payload, item * RECORD + 4)[0]
                for item in (*REWARDS, NORMAL_SHARD)}

    before = counts(SUPPLIED / WIN_SEED)
    after = counts(out)
    added = {item: amount - before[item] for item, amount in after.items()}
    expected = {**REWARDS, NORMAL_SHARD: SHARD_COUNT}
    evidence = {'before': before, 'after': after, 'added': added, 'expected': expected}
    if continued_from is not None:
        evidence['win_save'] = counts(raid.QA / continued_from)
    (out / 'ro-raid-bag.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    raid.require(all(added[item] == n for item, n in REWARDS.items()),
                 f'Stock raid reward counts differ; see {out / "ro-raid-bag.json"}')
    if continued_from is not None:
        raid.require(after == evidence['win_save'], 'Continued inventory differs from the authenticated win save')
    if continued_from is not None or require_shards:
        raid.require(added[NORMAL_SHARD] == SHARD_COUNT,
                     f'Missing Normal Tera Shard reward; see {out / "ro-raid-bag.json"}')


def verify(plan, leg):
    out = raid.QA / plan['label']
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    den_install = r'\[raid-den\] installed 1 mode=apply hooks=2/2 .*'
    ordered(log, INSTALL)
    ordered(log, den_install)
    if leg == 'continue':
        result.verify(plan)
        ordered(log, r'\[raid-den\] load kept=1 of 1',
                r'\[raid-den\] read boss=14 kind=gone answer=1 apply=1')
        raid.require('[raid-rules] arm ' not in log, 'Continue unexpectedly admitted a raid')
        verify_bag(out, continued_from=plan['qa_save_seed'])
        return

    ordered(log, r'\[raid-den\] read boss=14 kind=gone answer=0 apply=1', ARM, START, TICK)
    stats = read(out / 'gi-raid-run.json')
    raid.require(stats['boss_cfg_reads'] > 0, 'No Noibat boss battle config read')
    if leg == 'admit':
        ordered(log, START, CHEER)
    else:
        ordered(log, START, WIN, r'\[raid-den\] clear boss=14 utc_s=\d+ respawn=midnight apply=1',
                r'\[raid-den\] save count=1')
        raid.require((out / 'save/save_0/main.rdx').stat().st_size == 24, 'Den clear missing after native Save')
        result.verify(plan)
        verify_bag(out, require_shards='shards_manifest_sha256' in plan['ro_raid'])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plan', type=Path, nargs='?')
    modes = cli.add_mutually_exclusive_group()
    modes.add_argument('--check', action='store_true', help='Static overlay and plan validation only')
    modes.add_argument('--stage-seed', action='store_true', help='Prepare the private win seed without running')
    args = cli.parse_args()
    if args.stage_seed and args.plan is None:
        stage_win_seed()
        return 0
    if args.plan is None or args.stage_seed:
        cli.error('provide a plan or use --stage-seed alone')
    with patch.object(raid, 'kind_of', return_value=KIND):
        plan, _ = raid.read_plan(args.plan)
        raid.require(plan[raid.LAYER]['boss'] == 'stock', 'RO requires the stock Noibat path')
        variant = plan['ro_raid']
        leg = variant['leg']
        raid.require(variant['variant'] == VARIANT and leg in {'admit', 'win', 'continue'}, 'Unknown RO variant or leg')
        if leg == 'continue':
            producer = producer_spec(plan, args.plan.parent)
            if not args.check:
                result.verify(read(producer.parent / Path(read(producer)['command'][-1])))
        else:
            seed = WIN_SEED if leg == 'win' else SOURCE_SEED
            raid.require(plan.get('supplied_save_seed') == seed and 'qa_save_seed' not in plan,
                         'Wrong RO supplied save')

        shard_stage = nullcontext()
        if 'shards_manifest_sha256' in variant:
            import RS_raid_shards as shards

            raw = (shards.OUT / shards.MANIFEST).read_bytes()
            raid.require(sha256(raw).hexdigest() == variant['shards_manifest_sha256'],
                         'RS shard overlay manifest changed')
            shard_stage = patch.object(overlay, 'overlay_stack', shards.overlay_stack)
        with shard_stage:
            if args.check:
                overlay.check(plan)
                print(f'{VARIANT} {leg}: sealed stage stack and plan passed')
                return 0
            status = overlay.run(args.plan)
        if status == 0:
            verify(plan, leg)
        return status


if __name__ == '__main__':
    raise SystemExit(main())
