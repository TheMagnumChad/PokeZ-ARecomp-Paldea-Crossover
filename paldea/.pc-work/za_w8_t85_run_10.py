"""W8 B-07i/j/k: why the separate-root ride object T-poses the player (CLAUDE-W8-HANDOFF.md, B-07 review).

B-07g/h rendered the Pokemon at the player's root at scale 1 (the marker scale and sentinel were ignored live), but
the player was T-posed with the default appearance from the first capture, before any host write. The child layers
(B-07e/f) kept the player intact but showed no Pokemon. These three runs isolate the cause. All three use the
ride-mount-08b host (no model follower, which only ever wrote the template's file copy) and species 25 (no W12):
  k  layer za-ride-model-sibling-25 (the B-07g layer) on 08b: host 09 or the layer?
  i  layer za-ride-model-sibling-first-25: ride object root 0, Player root 1. Does root order decide the binding?
  j  layer za-ride-model-sibling-empty-25: second root with no component. Does any second root break the player?
Same Vert Street route, inputs, 17 captures and stop 4650 as B-07e-h. Labels w8-b07-<v>. Hidden, muted, no user
input, private save copy, internal scripted input. Layers: W8_ride_model.py diag (k reuses the 'all' layer).
usage: za_w8_t85_run_10.py <i|j|k> [--dry-check]"""
from argparse import ArgumentParser
from contextlib import redirect_stdout
from io import StringIO
import json

import za_w8_t85_run_09 as r9

NEW = {
    'k': {'host': '08b', 'layers': ('za-ride-model-sibling-25',), 'w12': False, 'env': {}},
    'i': {'host': '08b', 'layers': ('za-ride-model-sibling-first-25',), 'w12': False, 'env': {}},
    'j': {'host': '08b', 'layers': ('za-ride-model-sibling-empty-25',), 'w12': False, 'env': {}},
}
r9.VARIANTS.update(NEW)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('variant', choices=sorted(NEW))
    cli.add_argument('--dry-check', action='store_true')
    args = cli.parse_args()
    plan, host, exe, label, seed_sha = r9.inputs(args.variant)
    runner = r9.adapted_runner(args.variant, plan, host, exe, label, seed_sha)
    if args.dry_check:
        print(json.dumps({'label': label, 'stop': plan['stop_frame'], 'captures': len(plan['capture_frames']),
                          'variant': NEW[args.variant]}))
    else:
        with redirect_stdout(StringIO()) as captured:
            status = runner()
        out = r9.qa_source.QA / label
        log = r9.qa_source.bounded_bytes(out / 'game.log', 16 << 20).decode('utf-8', errors='replace')
        print(json.dumps({'status': status, 'runner_tail': captured.getvalue()[-800:],
                          'native_receipt_sha256': r9.native_receipt(label) if status in (None, 0) else None,
                          'ride_lines': [l for l in log.splitlines() if l.startswith('[qa-ride]')][:500],
                          'crash_lines': [l for l in log.splitlines() if 'crash' in l.lower() or 'fatal' in l.lower()][:20],
                          'variant': NEW[args.variant], 'frames_for_review': plan['capture_frames']},
                         sort_keys=True), flush=True)
