"""W12: bake ChatGPT AR's real icons (private/w12/icons-ar-01) into a W12 species mod folder before it is sealed.

AR_apply_icons.py patches a QA mount at mount time; this writes the same verified files (AR's manifest hash, size
and SHA-256 per file, path pattern, catalogue icon reference) into the mod itself, so a sealed -02 carries them and
tests need no extra step. Groups: ported, remapped, custom and remapped_form (the last needs W12_remap_forms.py
to have run first, so the 7 past-#1010 forms have catalogue rows). Strict: every reference is checked first and
nothing is written if any row fails. Replacements are atomic (temp file + replace), so hard-linked copies of
another folder are never written through.
Never point it at a folder a test mounts: it refuses the sealed w12-sv-pokemon.
Any Python. Usage: W12_bake_icons.py --mod w12-sv-pokemon-02 [--groups ported,remapped,custom,remapped_form]
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import AR_apply_icons as AR  # noqa: E402

MODS = AR.W12 / 'mods'
GROUPS = ('ported', 'remapped', 'custom', 'remapped_form')


def bake(name, groups=GROUPS):
    if name == 'w12-sv-pokemon':
        raise SystemExit('refusing the sealed w12-sv-pokemon; bake into a new version folder')
    dest = MODS / name
    if dest.resolve(strict=True) != dest or not (dest / 'mod.json').is_file():
        raise SystemExit('not a W12 mod folder: %s' % dest)
    manifest, files = AR.layer()
    catalog = AR.catalogue((dest / 'romfs' / AR.CATALOG).read_bytes())
    pending, unchanged, errors, skipped = {}, 0, [], 0
    for rel, (row, body) in files.items():
        if row['group'] not in groups:
            skipped += 1
            continue
        key = (row['za_species'], row['form'])
        entry = catalog.get(key)
        if (not entry or rel not in AR.paths(entry['f1'], entry['f6'])
                or not (dest / 'romfs/ik_pokemon/data' / entry['f1']).is_file()):
            errors.append('%s-%s %s' % (key[0], key[1], rel))
            continue
        target = dest / rel
        if target.is_file() and sha256(target.read_bytes()).hexdigest() == row['sha256']:
            unchanged += 1
        else:
            pending[target] = body
    if errors:
        raise SystemExit(json.dumps({'ok': False, 'errors': len(errors), 'first': errors[:10]}))
    for target, body in pending.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        stream = NamedTemporaryFile(dir=target.parent, suffix='.ar-tmp', delete=False)
        temporary = Path(stream.name)
        try:
            with stream:
                stream.write(body)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    return {'ok': True, 'mod': name, 'written': len(pending), 'already': unchanged, 'skipped_groups': skipped,
            'ar_manifest_sha256': sha256((AR.STAGE / AR.MANIFEST).read_bytes()).hexdigest(),
            'coverage': manifest['coverage']}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mod', required=True)
    ap.add_argument('--groups', default=','.join(GROUPS))
    a = ap.parse_args()
    print(json.dumps(bake(a.mod, tuple(a.groups.split(',')))))


if __name__ == '__main__':
    main()
