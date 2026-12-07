"""XW: self-check of the patch chain XW_hfr_stage0.patch -> XW_present.patch -> XW_ui_gate.patch (static, no compiler).
Each patch applies on the text the one before produced (mh-74 composed units; objects.c = host HEAD, pinned), every
anchor unique, each step strips back byte for byte, new externals exactly the listed qa_ names, no new definition
conflicts / use-before-declaration (MH_cscan), string literals close on their line, switches read.
  XW_present_check.py [--cached D:/Games/Paldea/temp/xw]   (same option as XW_hfr_check.py)
"""
import json
import sys
from pathlib import Path

import XW_hfr_check as H

M = H.M
CHAIN = [(H.PATCH, H.EXPORTS, {'runtime/hle/framepace.c': ('LARECOMP_HFR', 'LARECOMP_INPUT_KEY')}),
         (H.HERE / 'XW_present.patch', {'qa_hfr_vsync_gate'},
          {'runtime/hle/framepace.c': ('LARECOMP_HFR_PACE', 'LARECOMP_HFR_FALLBACK', 'LARECOMP_HFR_MIN'),
           'runtime/nvn/vulkan/device.c': ('LARECOMP_HFR_PRESENT',)}),
         (H.HERE / 'XW_ui_gate.patch', set(), {'runtime/hle/framepace.c': ('LARECOMP_HFR_TICK_GATE',)})]


def step(text, patch, exports, switches):
    edits = H.read_edits(patch.read_bytes())
    found, out = set(), dict(text)
    for unit, hunks in edits.items():
        cooked = H.apply(text[unit], hunks)
        assert H.apply(cooked, hunks, reverse=True) == text[unit], f'{patch.name} {unit}: no exact strip'
        r, c = text[unit].decode('utf-8'), cooked.decode('utf-8')
        added = set(c.splitlines()) - set(r.splitlines())
        found |= M.exported(added)
        assert all(H.literals_close(ln) for ln in added), f'{patch.name} {unit}: open string literal'
        before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
        assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], f'{patch.name} {unit}: conflict'
        known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
        order = [(e.kind, e.name, e.line) for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known]
        assert not order, f'{patch.name} {unit}: use ahead of declaration {order[:3]}'
        for s in switches.get(unit, ()):
            assert f'ENV("{s}")' in c, f'{patch.name}: {s} not read'
        out[unit] = cooked
    assert found == exports and all(n.startswith('qa_') for n in found), f'{patch.name}: externals {sorted(found)}'
    return out, {u: len(h) for u, h in edits.items()}


def main(argv):
    cached = argv[argv.index('--cached') + 1] if '--cached' in argv else None
    text = H.composed(cached)
    raw = (M.clock.REPO / H.NEW_UNIT).read_bytes()
    assert M.h(M.lf(raw)) == H.NEW_UNIT_SHA, 'objects.c changed since pinned'
    text[H.NEW_UNIT] = raw
    report = []
    for patch, exports, switches in CHAIN:
        text, hunks = step(text, patch, exports, switches)
        report.append({'patch': patch.name, 'hunks': hunks})
    print(json.dumps({'self_check': 'ok', 'chain': report,
                      'final_sha256': {u: M.h(b) for u, b in sorted(text.items())}}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
