"""Static provider for the TT2 revision of the tt-bbq host module (TT2_bbq.c; UD block in TT_merge.md).

Same claims, hooks, install and input patch as TT_build (it is reused with TT2_bbq.c as the hook text); TT2 adds:
  * TTBQ v2 data (TT_bbq_stage.py --rev2, private TT/bbq-02-{stock,compass}),
  * the SV page model and its drawer (tt2_draw on the player thread after the key queue),
  * DonutSelect page pins TT2_DS_* (all 0) behind TT2_LIST_PINNED 0 (NY / TR-NE-1 trace pins them).

  python -B TT2_build.py check       TT_build checks on TT2_bbq.c + TT2 rules + both v2 tables
  python -B TT2_build.py self-test   check + TT_build's must-refuse edits + TT2's must-refuse edits
  python -B TT2_build.py env [compass]   the two data env values for a run spec
Static only: no compiler, host build, game or lock.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import TT_build as base  # noqa: E402

HOOK = HERE / 'TT2_bbq.c'
DS_PINS = ('TT2_DS_OPEN', 'TT2_DS_COUNT', 'TT2_DS_ROW', 'TT2_DS_STATE', 'TT2_DS_CURSOR', 'TT2_DS_TOTAL', 'TT2_DS_CLOSE')
TT2_SOURCES = ('TT2_build.py', 'TT2_bbq.c', 'TT_build.py', 'TT_bbq_stage.py', 'TT_merge.md')
require = base.require
BASE_RULES = base.static_rules
BASE_TABLE = base.table
function_body = base.function_body


def static_rules(text):
    """TT_build's rules (with TT_UI_PINNED read through TT2_LIST_PINNED) plus the TT2 UI / data rules."""
    require('#define TT2_LIST_PINNED 0 ' in text, 'TT2_LIST_PINNED must stay 0 until NY pins the DonutSelect page')
    require(text.count('#define TT_UI_PINNED TT2_LIST_PINNED\n') == 1, 'TT_UI_PINNED follows TT2_LIST_PINNED')
    out = BASE_RULES(text.replace('#define TT_UI_PINNED TT2_LIST_PINNED\n', '#define TT_UI_PINNED 0\n', 1))
    for pin in DS_PINS:
        require(f'#define {pin} UINT64_C(0)\n' in text, f'{pin} stays 0 in this revision (no trace evidence yet)')
    require('#error "TT2_LIST_PINNED needs every DonutSelect page call pinned (NY trace)"' in text, 'pin guard')
    loader = function_body(text, 'static const char *tt_load_table(')
    require("h[0] != 2u" in loader and '"table-text"' in loader and '"table-rule"' in loader, 'TTBQ v2 loader')
    tick = function_body(text, 'static void tt_tick(')
    require(tick.index('tt_handle(cpu, key);') < tick.index('tt2_draw(cpu);'), 'drawer runs after the key queue')
    draw = function_body(text, 'static void tt2_draw(')
    require(not re.search(r'w7_|tt_buy|tt_handle|codehooks', draw), 'drawer: model copy and output only')
    state = function_body(text, 'static enum TtBoardState tt_board_state(')
    require('case TT2_R_FLAG: return tt_open_gate || tt2_rule[b->lock_type].value' in state and
            'default: return TT_B_LOCKED;' in state, 'rule kinds (never = locked)')
    require('rule-open' not in state, 'no unresolved rule state in TT2')
    pack = function_body(text, 'static void tt_pack(')
    require('q[1] = s->slots[k].pad[0];' in pack, 'drawn variant kept in the sidecar slot byte 1')
    unpack = function_body(text, 'static bool tt_unpack(')
    require('q[1] < tt_m[q[0]].variants ? q[1] : 0u' in unpack, 'variant bounds on load')
    listed = function_body(text, 'static bool tt2_listed(')
    require('TT2_V_HIDDEN_LOCKED && tt_board_state(r) != TT_B_LOCKED' in listed, 'SV lock view types')
    handle = function_body(text, 'static void tt_handle(')
    require('tt_border[tt_cursor]' not in handle and handle.count('tt2_vis[tt_cursor]') >= 2,
            'board cursor walks the listed rows')
    return {**out, 'tt2_rules': 'ok', 'ds_pins_unset': len(DS_PINS)}


def table(compass=False):
    import TT_bbq_stage as st
    root = st.OUT2[compass]
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    body = (root / 'host/bbq.bin').read_bytes()
    require(f'{st.fnv64(body):016x}' == manifest['table_fnv64'], 'staged TT2 table hash differs from its manifest')
    st.parse2(body)
    return str(root / 'host/bbq.bin'), manifest['table_fnv64']


def _bind():
    base.HOOK = HOOK
    base.static_rules = static_rules
    base.table = table
    if base.REFUSALS[0][0] == '#define TT_UI_PINNED 0\n':
        base.REFUSALS = [('#define TT_UI_PINNED TT2_LIST_PINNED\n', '#define TT_UI_PINNED 1\n')] + base.REFUSALS[1:]


def units(defines=None):
    """MH provider shape (TT_build.units on TT2_bbq.c)."""
    _bind()
    return base.units(defines)


def merged_requirements(main_text):
    return base.merged_requirements(main_text)


def fields():
    _bind()
    out = base.fields()
    out.update(kind='tt_bbq_host_rev2', revision_of='tt-bbq (TT_bbq.c, mh-60)', authored_hook_sha256=base.digest(HOOK))
    return out


def check():
    _bind()
    out = base.check()
    out['kind'] = 'tt_bbq_host_rev2'
    out['revision_of'] = 'tt-bbq (TT_bbq.c, mh-60)'
    out['install'] += ' ... table=v2 texts=218 rev=tt2'
    return out


REFUSALS = [
    ('#define TT2_LIST_PINNED 0 ', '#define TT2_LIST_PINNED 1 '),
    ('#define TT2_DS_ROW UINT64_C(0)\n', '#define TT2_DS_ROW UINT64_C(0x2b927a0)\n'),
    ('    tt2_draw(cpu);\n}', '}'),
    ('        q[1] = s->slots[k].pad[0];               /* TT2: drawn variant */\n', '        q[1] = 0;\n'),
    ('    default: return TT_B_LOCKED;\n', '    default: return TT_B_OPEN;\n'),
    ('h[0] != 2u', 'h[0] != 1u'),
    ('(v == TT2_V_HIDDEN_LOCKED && tt_board_state(r) != TT_B_LOCKED)', '(v == TT2_V_HIDDEN_LOCKED)'),
    ('    const bool open = tt_view != TT_CLOSED;\n', '    const bool open = tt_view != TT_CLOSED;\n    tt_buy(cpu, 0);\n'),
]


def self_test():
    _bind()
    result = base.self_test()     # TT_build's checks and its 10 must-refuse edits, on TT2_bbq.c
    text = HOOK.read_bytes().decode('utf-8').replace('\r\n', '\n')
    refused = 0
    for old, new in REFUSALS:
        require(text.count(old) == 1, f'missing or repeated test anchor {old!r}')
        try:
            static_rules(text.replace(old, new, 1))
        except (ValueError, KeyError, AssertionError, IndexError):
            refused += 1
            continue
        raise AssertionError(f'accepted invalid edit: {old!r} -> {new!r}')
    import TT_bbq_stage as st
    for compass in (False, True):
        root = st.OUT2[compass]
        files = {r: (root / r).read_bytes() for r in ('host/bbq.bin', 'rows.json')}
        st.self_test2(files)
    return {**result, 'tt2_refusal_fixtures': len(REFUSALS), 'tt2_refused': refused, 'tt2_self_test': 'ok',
            'hook_sha256': sha256(HOOK.read_bytes()).hexdigest()}


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['env']:
        p, h = table(args[1:] == ['compass'])
        print(json.dumps({base.DATA_ENVS[0]: p, base.DATA_ENVS[1]: h}))
    elif args in ([], ['check'], ['self-test']):
        r = self_test() if args == ['self-test'] else check()
        Path('D:/Games/Paldea/temp/tt2-build-out.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
        print(json.dumps({k: r[k] for k in ('rules', 'pins', 'added_bytes') if k in r} |
                         {k: r[k] for k in ('self_test', 'refused', 'refusal_fixtures', 'tt2_refused',
                                            'tt2_refusal_fixtures') if k in r}))
    else:
        raise SystemExit(__doc__)
