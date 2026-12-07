"""Install just the verified item sprite in the existing private mod and test profile."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from delibird_user_test import MOD, P, ROOT, STONE_ICON, inventory, verify, write_json
from za_native_trace_packs import trace_rows


def main():
    verify()
    before = inventory(ROOT/'save')
    integration = MOD.parent
    candidate = integration/'gameplay-revision-03'
    atlas = candidate/'romfs'/STONE_ICON
    payload = atlas.read_bytes()
    observation = integration/'gameplay-replays/revision-04'
    receipt = json.loads((observation/'receipt.json').read_text())
    assert receipt['exit_code'] == 0 and receipt['playable_save_unchanged']
    assert (observation/'data/mods/mega-delibird/romfs'/STONE_ICON).read_bytes() == payload
    with (observation/'romfs-reads.log').open('rb') as trace:
        assert any(path == STONE_ICON.encode() and offset == 0 and size == len(payload)
                   for path, offset, size, _ in trace_rows(trace)), 'Game did not read the complete icon'
    row = {'path': STONE_ICON, 'bytes': len(payload), 'sha256': sha256(payload).hexdigest()}
    for base, manifest in ((MOD/'romfs', MOD/'manifest.json'),
                           (ROOT/'data/mods/mega-delibird/romfs', ROOT/'installed-mod.json')):
        contents = json.loads(manifest.read_text())
        assert not any(r['path'] == STONE_ICON and r != row for r in contents['files'])
        image = base/STONE_ICON
        image.parent.mkdir(parents=True, exist_ok=True)
        if image.exists():
            assert image.read_bytes() == payload
        else:
            image.write_bytes(payload)
        if row not in contents['files']:
            contents['files'].append(row)
        pending = manifest.with_suffix('.pending.json')
        write_json(pending, contents)
        pending.replace(manifest)

    # Clear invisible RGB so Windows previews and thumbnails show the transparent canvas cleanly.
    preview = np.array(Image.open(candidate/'Delibitite.png').convert('RGBA'))
    preview[preview[:, :, 3] == 0, :3] = 0
    Image.fromarray(preview).save(candidate/'Delibitite-clean.png')
    assert inventory(ROOT/'save') == before
    verify()
    print(json.dumps(dict(icon=row, native_read_verified=True, existing_save_preserved=True)), flush=True)


if __name__ == '__main__':
    main()
