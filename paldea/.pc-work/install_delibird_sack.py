"""Publish the viewed sack correction to the same private Z-A test profile."""
import json
from pathlib import Path
import re
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from delibird_user_test import MOD, ROOT, inventory, verify
from install_delibird_live_revision import complete_reads, publish


def main():
    verify()
    label, = sys.argv[1:]
    assert re.fullmatch(r'baseline-[0-9]{2}', label)
    before = inventory(ROOT/'save')
    current = ROOT/'data/mods/mega-delibird/romfs'
    manifest = json.loads((ROOT/'installed-mod.json').read_text())
    assert manifest['revision'] == 'live-04' and manifest['team_portrait_read_verified']
    candidate = MOD.parent/'gameplay-sack-02/romfs'
    patches = inventory(candidate)
    existing = inventory(current)
    assert len(patches) == 10 and patches.keys() <= existing.keys()
    assert all(name.startswith('ik_pokemon/data/pm0225/pm0225_51_00/') for name in patches)
    replay = MOD.parent/'gameplay-replays'/label
    receipt = json.loads((replay/'receipt.json').read_text())
    assert receipt['sack_candidate'] and receipt['form_fixture'] and receipt['playable_save_unchanged']
    assert receipt['exit_code'] == 0 and {1870, 1950, 2390} <= set(receipt['frames'])
    need = {name for name in patches if name.endswith(('pm0225_51_00.trmdl', 'pm0225_00_00.trmbf'))}
    assert len(need) == 2 and need <= complete_reads(replay, patches)
    expected = existing | patches
    assert inventory(replay/'data/mods/mega-delibird/romfs') == expected

    output = MOD.with_name('MegaDelibird_PrivateMod_Live_05')
    output.mkdir()
    shutil.copytree(current, output/'romfs')
    shutil.copytree(candidate, output/'romfs', dirs_exist_ok=True)
    assert inventory(output/'romfs') == expected
    manifest.update(revision='live-05', verified_sack_run=str(replay), files=[
        dict(path=path, bytes=size, sha256=digest) for path,(size,digest) in sorted(expected.items())])
    publish(output, manifest, before, 'live-04')
    print(json.dumps(dict(installed=True, assets=len(expected), save_preserved=True, sack_review=label)), flush=True)


if __name__ == '__main__':
    main()
