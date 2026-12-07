"""W17 layers on W12's w12-sv-pokemon-02 (7 extra forms past #1010 + real icons; CLAUDE-W16-HANDOFF.md 2026-11-30).

Same mount as za_w12_for_w17 (hard links on the D: volume, the personal array as a real byte copy for W17's slot-2
patch), but the source is mods/w12-sv-pokemon-02 mounted under the old name mods/w12-sv-pokemon (the alias rule:
mod.json is unchanged, so W17_mount, AR icons and mod order see the same layout). Never mount both W12 folders.

Pin: MANIFEST_SHA (set it to the `sealed w12-sv-pokemon-02 ... manifest <sha>` line of private/w12/build-02.log).
While it is None the layer accepts the manifest only if it equals build-02-receipt.json's sealed hash, was built
from -01 90fd765b..., and the log ends with `end`; the hash used is returned in the layer result either way.
Each manifest row is size-checked by stat (no 5 GB rehash; the build sealed them).

LAYERS (run_unified_za_qa signature (value, data)):
  W17_w12_02.mount        -> W12 -02 + W17_mount            (TR-W17-4 on -02: run_w17_full_qa.py --w12-02)
  W17_flags_layer_02.mount -> the same + shared W7 flag table (TR-W17-5 on -02: run_w17_flags_qa.py --w12-02)
Static module: nothing here launches the game or takes the lock.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from sv_source import fixture_or_selected

SV_SOURCE = fixture_or_selected()
W12 = SV_SOURCE.workspace(Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12'))
SOURCE = W12 / 'mods' / 'w12-sv-pokemon-02'
MOUNT_AS = 'w12-sv-pokemon'
FROM_SHA = '90fd765b72f1f8592b75f01d5f7b385feb32339d9d4441b54286bcc6d9cbc6dd'
MANIFEST_SHA = "27f5822ac737a82d9baa3aeef8ef02788547f8d741e6b768ad279b2cddcdb116"   # pinned by lead from build-02.log
REAL_COPY = {'romfs/avalon/data/personal_array.bin'}
NEW_FORMS = ((832, 1), (832, 2), (832, 3), (796, 1), (796, 2), (793, 1), (788, 1))


def checked_manifest():
    raw = (SOURCE / 'overlay-manifest.json').read_bytes()
    digest = sha256(raw).hexdigest()
    if SV_SOURCE.game:
        receipt = json.loads((W12 / 'build-02-receipt.json').read_bytes())
        if receipt.get('sv_identity') != SV_SOURCE.identity() or receipt['sealed']['manifest_sha256'] != digest:
            raise ValueError('W12 -02 receipt belongs to a different SV source or manifest')
    elif MANIFEST_SHA is not None:
        if digest != MANIFEST_SHA:
            raise ValueError('w12-sv-pokemon-02 manifest is not the pinned build')
    else:
        receipt = json.loads((W12 / 'build-02-receipt.json').read_bytes())
        log = (W12 / 'build-02.log').read_text(encoding='utf-8', errors='replace').split()
        if (receipt['sealed']['manifest_sha256'] != digest or receipt['from']['manifest_sha256'] != FROM_SHA
                or not log or log[-1] != 'end'):
            raise ValueError('w12-sv-pokemon-02 is not a finished, sealed build-02 from -01 90fd765b...')
    manifest = json.loads(raw)
    if manifest['mod'] != SOURCE.name or manifest.get('sv_identity') != SV_SOURCE.identity():
        raise ValueError('Unexpected W12 -02 manifest')
    return manifest, digest


def mount_w12(data, *, source=None, seal=None):
    source = SOURCE if source is None else source
    data = Path(data)
    mods = data / 'mods'
    if mods.is_dir() and any(p.name.startswith('w12-sv-pokemon') for p in mods.iterdir()):
        raise ValueError('A W12 Pokémon mod is already mounted (mount only one W12 folder)')
    manifest, digest = checked_manifest() if seal is None else seal
    target = mods / MOUNT_AS
    for row in manifest['files']:
        if (source / row['relative_file']).stat().st_size != row['size']:
            raise ValueError(f'{source.name} file changed size: ' + row['relative_file'])
    for row in manifest['files']:
        rel = row['relative_file']
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if rel in REAL_COPY:
            shutil.copyfile(source / rel, dest)
        else:
            os.link(source / rel, dest)
    personal = target / 'romfs/avalon/data/personal_array.bin'
    if personal.exists() and os.stat(personal).st_nlink != 1:
        raise ValueError('personal array must be a private copy')
    return {'source': source.name, 'mounted_as': MOUNT_AS, 'manifest_sha256': digest,
            'pinned': seal is not None or MANIFEST_SHA is not None, 'files': len(manifest['files'])}


def mount(value, data):
    if value not in ('hyperspace', 'lumiose', 'region'):
        raise ValueError('Expected hyperspace, lumiose or region')
    w12 = mount_w12(data)
    import W17_mount
    return {'mode': 'w17', 'value': value, 'w12': w12, 'w17': W17_mount.mount(data, value)}


if __name__ == '__main__':
    manifest, digest = checked_manifest()
    print(json.dumps({'manifest_sha256': digest, 'pinned': MANIFEST_SHA is not None, 'files': len(manifest['files'])}))
