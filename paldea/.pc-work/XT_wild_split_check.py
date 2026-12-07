"""Self-check for XT_wild_split.patch (unapplied; create/release split, default off). Static: no compiler, no game.
1. `git apply --check` in an empty temp repo: the patch only adds .pc-work/XT_wild_split.c.
2. Hook addresses, offsets and spawner vtables equal W5R_slot53_gate.c's (slot 22, outer callback, player getter,
   outer flag +0x2c8, pending-54 +0x348, outer centre +0x280, the four vtables).
3. Default off (unset env = return), range 10..200 / on = 60, refusal with the gate trace, restore-after-call logic,
   no write to the release path (the callback is pass-through), log lines.
MH merge (packaging): include after XT_wild_cap.c in runtime/main.c, call wspl_install() from the module installer,
module key 'wild-split', env LARECOMP_W5R_CREATE_RANGE (VH allowlist). Rides with layer xt-city-spawns-06k2 (80 m).
Usage: XT_wild_split_check.py
"""
import re, subprocess, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE / 'XT_wild_split.patch'
patch = P.read_text()
src = '\n'.join(l[1:] for l in patch.splitlines() if l.startswith('+') and not l.startswith('+++'))
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['git', 'init', '-q', d], check=True)
    r = subprocess.run(['git', '-c', 'protocol.allow=never', 'apply', '--check', str(P)], cwd=d, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
assert patch.count('new file mode') == 1 and patch.count('diff --git') == 1, 'patch must only add XT_wild_split.c'
gate = (HERE / 'W5R_slot53_gate.c').read_text()
mine = {k: re.search(rf'#define WSPL_{k}\s+(0x[0-9a-f]+)', src)[1] for k in
        ('SLOT22', 'OUTER_CB', 'PLAYER', 'OUTER_FLAG', 'PEND54', 'CENTER')}
assert mine['SLOT22'] in re.search(r'w5g_entry\[W5G_HOOKS\] = \{([^}]*)\}', gate)[1].split(',')[0]
assert mine['OUTER_CB'] == '0xdc6514' and '0xdc6514' in gate
assert re.search(r'#define W5G_PLAYER\s+(0x[0-9a-f]+)', gate)[1] == mine['PLAYER']
for k, off in (('OUTER_FLAG', '0x2c8'), ('PEND54', '0x348'), ('CENTER', '0x280')):
    assert mine[k] == off and f'spawner + {off}' in gate, k
vt = lambda s, n: re.search(rf'{n}\[\] = \{{([^}}]*)\}}', s)[1].replace(' ', '')  # noqa: E731
assert vt(src, 'wspl_vtables') == vt(gate, 'w5g_vtables'), 'spawner vtables differ'
for needle in ('getenv("LARECOMP_W5R_CREATE_RANGE")', 'if (!v) return;', '!strcmp(v, "on") ? 60.0', 'c >= 10.0 && c <= 200.0',
               'getenv("LARECOMP_W5R_GATE_TRACE")', 'if (!raced) wspl_write(spawner + WSPL_OUTER_FLAG, &outer, 1);',
               'wspl_slot22_o(c);', '[wsplit] installed', '[wsplit] tally', '[wsplit] refused'):
    assert needle in src, needle
body = src[src.index('static void wspl_outer'):src.index('static void wspl_slot22')]
assert 'wspl_write' not in body and body.count('wspl_outer_o(c);') == 1, 'callback must stay pass-through'
s22 = src[src.index('static void wspl_slot22'):src.index('static void wspl_install')]
assert s22.count('wspl_slot22_o(c);') == 4, 'every path calls the original exactly once'
print('XT_wild_split.patch check passed:', len(src.splitlines()), 'lines, constants = W5R_slot53_gate.c')
