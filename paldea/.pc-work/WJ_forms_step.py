"""WJ r26: install step for the ten form entries with no official text (owner chose option B, 2026-12-04).

Writes {ws}wj-forms-text-02 = the zukan_comment_A bank of w12-03c-dex-01 with the ten `_001` rows set, 11 languages.
  default --forms B : the project's two-sentence entries (WJ_forms_text_b2.layer; byte-equal to private/wj-forms-text-B-04 = B-02 + Korean Rockruff
                      name fix (B-03) + Mosslax's owner-written entry (B-04) + typographic ’ / JPN-KO 'a sort of' (B-05)
                      + Decorator Smeargle, Paradox 881-883 entries and category (B-06); 44 files incl. zkn_type)
  --forms A         : each form shows its normal form's entry (WJ_forms_text.layer; = private/wj-forms-text-A-01)
check rebuilds, byte-compares the written layer, and (choice B, retained fixture) byte-compares every file with private/wj-forms-text-B-06
(choice A: with wj-forms-text-A-01). The reference layers are read from the private root, never keyed.
Usage: WJ_forms_step.py build|check [--forms A|B]   (via WJ_player_steps.py [--profile P] wj-forms-text build|check [--forms A])
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_forms_text as F           # noqa: E402
TEN = dict(F.FORMS)                  # the ten forms (WJ_forms_text_b4 adds Mosslax to F.FORMS)
import WJ_forms_text_b6              # noqa: E402,F401  (B-06: B-05 + Decorator Smeargle, Paradox 881-883 text + category)
import WJ_forms_text_b2 as B        # noqa: E402

NAME = 'wj-forms-text-02'
REF = {'A': 'wj-forms-text-A-01', 'B': 'wj-forms-text-B-06'}
REF_ROOT = Path('D:/Games/Paldea/pc-agent-20' '261114/private')     # split literal: never rewritten by WJ_player_steps


def files(choice):
    if choice == 'B':
        return B.layer()[0]
    F.FORMS, keep = TEN, F.FORMS      # A-01 = the ten only (Mosslax keeps W18's line under A)
    try:
        return F.layer({s: 'A' for s in TEN.values()})[0]
    finally:
        F.FORMS = keep


def build(choice):
    out = F.out(NAME)
    body = files(choice)
    if out.exists():                       # own layer: rebuild in place, file by file (no tree removal)
        for rel in json.loads((out / 'manifest.json').read_text(encoding='utf-8'))['files']:
            (out / rel).unlink(missing_ok=True)
    for rel, b in body.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_bytes(b)
    (out / 'manifest.json').write_text(json.dumps({
        'layer': NAME, 'choice': choice, 'equals': REF[choice], 'on_top_of': 'w12-03c-dex-01',
        'files': {r: sha256(b).hexdigest() for r, b in sorted(body.items())}}, indent=1), encoding='utf-8')
    return check(choice)


def check(choice):
    out = F.out(NAME)
    m = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
    body = files(choice)
    rebuilt = m['choice'] == choice and m['files'] == {r: sha256(b).hexdigest() for r, b in sorted(body.items())}
    on_disk = all(sha256((out / r).read_bytes()).hexdigest() == h for r, h in m['files'].items())
    ref = REF_ROOT / REF[choice]
    ref_files = json.loads((ref / 'manifest.json').read_text(encoding='utf-8'))['files']
    fixture = Path(out) == ref.parent / NAME      # a player's copy has its own base bank, so only the fixture must match
    same = sorted(ref_files) == sorted(body) and all((ref / r).read_bytes() == b for r, b in body.items())
    return {'layer': str(out), 'choice': choice, 'files': len(body), 'rebuild_equal': rebuilt, 'on_disk_equal': on_disk,
            f'byte_equal_{REF[choice]}': same, 'ok': rebuilt and on_disk and (same or not fixture)}


if __name__ == '__main__':
    args = sys.argv[1:]
    choice = args[args.index('--forms') + 1] if '--forms' in args else 'B'
    assert choice in REF, choice
    r = (build if args[:1] == ['build'] else check)(choice)
    print(json.dumps(r))
    raise SystemExit(0 if r['ok'] else 1)
