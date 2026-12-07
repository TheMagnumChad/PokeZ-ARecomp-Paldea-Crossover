"""Hidden mh-45 egg hatch QA using the QS2 Poco picnic route."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re

import HJ_p1_scene as hj
import QS2_run as qs
import RI_stage as stage
from BF_spec_lint import windows_length


STAGE = stage.OUT / 'stage' / 'ri-hatch-01'
RT_STAGE = STAGE.with_name('ri-hatch-02')
SA_STAGE = STAGE.with_name('ri-hatch-03')
NAMES = 'ri-names-English.bin'
CASES = {
    'nodemo': ('nodemo', STAGE),
    'qa': ('qa', STAGE),
    'full': ('qa', STAGE),
    'off': (None, STAGE),
    'qa-rt': ('qa', RT_STAGE),
    'full-rt': ('qa', RT_STAGE),
    'qa-sa': ('qa', SA_STAGE),
}
LABEL = re.compile(r'ri-hatch-(' + '|'.join(CASES) + r')-[a-z][0-9]{2}')
SWITCHES = {
    'HJ_MH_HOST': 'mh-45',
    'LARECOMP_HJ_PICNIC': '1',
    'LARECOMP_HJ_EGG': 'qa',
    'LARECOMP_HJ3_QA_PAIR': '0',
    'LARECOMP_QZ_EGG_STEPS': '1',
    'LARECOMP_RB_EGG_PARTY': '1',
}


def case_for(label):
    match = LABEL.fullmatch(label)
    hj.require(match is not None, 'Invalid RI QA label')
    return CASES[match[1]]


def files(root):
    manifest = json.loads((root / 'manifest.json').read_bytes())
    hj.require(manifest['label'] == root.name and manifest['mod'] == stage.MOD and not manifest['missing'],
               f'RI stage incomplete: {root}')
    hj.require(manifest['timelines']['outdoor'] in manifest['files'] and (root / NAMES).is_file(),
               'RI stage lacks its outdoor timeline or English name table')
    return manifest


def mount(value, data):
    mounted = hj.mount(value, data)
    _, root = case_for(data.parent.name)
    manifest = files(root)
    rel = Path('mods') / stage.MOD / 'romfs'
    for logical, row in manifest['files'].items():
        logical = stage.safe(logical)
        source = root / rel / logical
        target = data / rel / logical
        body = source.read_bytes()
        hj.require(sha256(body).hexdigest() == row['sha256'], f'RI stage digest mismatch: {logical}')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as output:
            output.write(body)
    return {**mounted, 'ri_stage': root.name, 'ri_files': len(manifest['files'])}


def check_plan(plan):
    base = hj.control('host', hj.sealed()[1])
    hj.require(plan.keys() == base.keys() and plan[hj.LAYER] == base[hj.LAYER] and plan['trace_reads'] is True,
               'RI plan must use the sealed HJ host ingredient')
    qs.nb.frames_ok(plan)
    label = plan['label']
    case = case_for(label)
    hj.require(not (hj.QA / label).exists() and not (hj.PRIVATE / 'runs' / label).exists(), f'{label} already used')
    seed = plan['qa_save_seed']
    hj.require(seed == 'qs2-seed-free-a01' and (hj.QA / seed / 'save/save_0/main').is_file(),
               'RI uses the sealed five-member QS2 seed and fills slot six with the egg')
    return case


def picnic(path, check):
    plan = qs.nb.load(path)
    mode, root = check_plan(plan)
    manifest = files(root)
    destination = hj.QA / plan['label'] / 'data' / 'mods' / stage.MOD / 'romfs'
    hj.require(all(windows_length(destination / stage.safe(p)) < 260 for p in manifest['files']),
               'RI stage would exceed the Windows mount path limit')
    hj.require(all(os.environ.get(k) == v for k, v in SWITCHES.items()) and os.environ.get('LARECOMP_RI_HATCH') == mode,
               'RI QA spec switches do not match its host and mode')
    if check:
        print(f"{plan['label']}: sealed HJ control and {len(manifest['files'])} files from {root.name}")
        return 0

    hj.HOST = SWITCHES['HJ_MH_HOST']
    hj.LABELS = {**hj.LABELS, 'host': plan['label']}
    env = {**hj.HOST_ENV, **{k: v for k, v in SWITCHES.items() if k != 'HJ_MH_HOST'}}
    if mode is not None:
        env.update(LARECOMP_RI_HATCH=mode, LARECOMP_RI_TABLES=str(root / NAMES),
                   LARECOMP_RI_TIMELINE=manifest['timelines']['outdoor'])
    scope = hj.host().runner(env)
    scope['LAYERS'][hj.LAYER] = 'RI_run'
    return scope['main'](path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('picnic', 'check-picnic'))
    parser.add_argument('plan', type=Path)
    args = parser.parse_args()
    return picnic(args.plan, args.mode == 'check-picnic')


if __name__ == '__main__':
    raise SystemExit(main())
