"""Run the GI2 raid and verify the real result alias against the private save."""
import sys
import re
from pathlib import Path

import GI2_raid_run as raid
import MH16_cv_build as cv


def verify(plan):
    label = plan['label']
    cont = 'qa_save_seed' in plan
    saved = raid.QA / plan.get('qa_save_seed', label) / 'save/save_0'
    main = cv.file_fnv((saved / 'main').read_bytes())
    _, schema = cv.schema()
    aliases = schema['aliases']
    index = aliases.index(plan[raid.LAYER]['alias'])
    lanes = [0] * len(aliases)
    lanes[index] = 3
    gens = cv.parse_cvx((saved / 'main.cvx').read_bytes())
    newest = max(gens, key=lambda g: g['seq'])
    own = [r for r in newest['records'] if r['schema'] == cv.SCHEMA_SHA]
    raid.require(newest['save'] == main and len(own) == 1 and
                 own[0]['keys'] == [cv.fnv(a) for a in aliases] and own[0]['lanes'] == lanes,
                 'Saved generation or raid reward bitmap differs')
    log = (raid.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    if cont:
        pattern = rf'load bound save={main:016x} generation={newest["seq"]} record=own other=0 imported=0 set=1 bits={cv.pack(lanes).hex()}$'
    else:
        raid.require(re.search(rf'^\[cv-sidecar\] latch alias={index} was=0 frame=\d+$', log, re.M),
                     'Raid result did not latch the expected alias')
        pattern = rf'save bound save={main:016x} generation={newest["seq"]} set=1 '
    raid.require(re.search(r'^\[cv-sidecar\] ' + pattern, log, re.M), 'Missing bound sidecar evidence')


if __name__ == '__main__':
    path = Path(sys.argv[1])
    plan, _ = raid.read_plan(path)
    if 'qa_save_seed' in plan:
        prior, _ = raid.read_plan(path.with_name(f"{path.name.split('_', 1)[0]}_{plan['qa_save_seed']}.json"))
        verify(prior)
    status = raid.run(path)
    if not status:
        verify(plan)
    sys.exit(status)
