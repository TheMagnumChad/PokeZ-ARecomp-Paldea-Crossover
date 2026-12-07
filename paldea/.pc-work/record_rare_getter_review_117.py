"""The named getter is not a virtual-dispatch stub; do not identify a predicate slot."""
import json
from pathlib import Path
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
path = P / 'reports/native-rare-getter-117.json'
r = json.loads(path.read_text())
assert r['exact_fde'] and r['instructions'] == 14 and not r['unsupported']
r['manual_getter_role_review_pending'] = False
r['bounded_review'] = {
    'whole_body_reviewed': True,
    'receiver': 'object pointer in x0; reads accessor pointer at receiver+0x70',
    'direct_effects': 'callee-saved native stack only; no receiver or external data stores visible in this body',
    'calls': [
        {'target': '0xe49d50', 'input': 'accessor pointer', 'result': 'low32 saved in callee-saved register', 'body_inspected': False},
        {'target': '0xe4dbe0', 'input': 'same receiver accessor pointer reloaded', 'result': 'low32 becomes second final-helper argument', 'body_inspected': False},
        {'target': '0xe5d1e8', 'kind': 'external tail', 'input': 'two low32 helper results', 'body_inspected': False},
    ],
    'virtual_dispatch_stub': False,
    'normalizer_predicate_slot_identified': False,
    'meaning_limit': 'Pinned authored symbol and its debug caller name this IsRare/shiny. Body has no vtable-slot access, so it does not itself associate either normalizer predicate with that meaning.',
    'next_dependency': 'Bounded relative-pointer metadata references to this exact named getter, without opening another function or data payload. Candidate table bases remain hypotheses until independently distinguished.',
    'runtime_or_live_domain_promoted': False,
}
path.write_text(json.dumps(r, indent=2) + '\n')
print('117 complete:14instructions; no predicate slot inferred; no callee body or runtime change.')
