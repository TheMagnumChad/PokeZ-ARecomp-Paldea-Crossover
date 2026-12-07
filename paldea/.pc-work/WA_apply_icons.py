"""Install the WA icon layer (private/icons-wa-01) into a fresh private W12 QA mount, in place of icons-ar-01.

Same checks and atomic writes as AR_apply_icons.apply (reused, not copied): only the layer root and its manifest
hash change. Run after the W12 mount and before boot; use one icon layer per mount, not both.
  python -B WA_apply_icons.py --check
  python -B WA_apply_icons.py --data D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/<label>/data [--include-forms]
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import AR_apply_icons as ar
from WA_stage_icons import STAGE, check

MANIFEST_SHA = '48814a275fb2b6a983ea3b0f10a66626b5559a2fa44e4c9dcd6b204eb4f2643d'   # icons-wa-10 sealed 2026-12-04


def _use_wa():
    raw = (STAGE / ar.MANIFEST).read_bytes()
    if sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError('WA manifest hash mismatch')
    ar.STAGE, ar.MANIFEST_SHA = STAGE, MANIFEST_SHA


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true')
    action.add_argument('--data')
    parser.add_argument('--include-forms', action='store_true')
    args = parser.parse_args()
    _use_wa()
    if args.check:
        print(json.dumps(dict(check(), manifest_sha256=MANIFEST_SHA, layer_files=len(ar.layer()[1]))))
    else:
        print(json.dumps(ar.apply(args.data, include_forms=args.include_forms)))


if __name__ == '__main__':
    main()
