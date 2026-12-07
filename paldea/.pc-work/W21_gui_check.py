"""Static EF13 checks with tiny authored data only."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

tools = Path(sys.argv[1]).resolve() / 'tools'
sys.path.insert(0, str(tools))
import crossover
import verify_release

def rejected(operation):
    try:
        operation()
    except (OSError, KeyError, ValueError):
        return
    raise AssertionError('Expected rejection')

with tempfile.TemporaryDirectory(dir=sys.argv[2]) as temp:
    base = Path(temp)
    install = base / 'production'
    mount = install / 'mount'
    mount.mkdir(parents=True)
    asset = mount / 'sample'
    asset.write_bytes(b'fixture')
    digest = hashlib.sha256(asset.read_bytes()).hexdigest()
    inventory = install / 'inventory.json'
    inventory.write_text(json.dumps({'files': {'sample': digest}}))
    config = {key: str(base / key) for key in ('za_game_folder', 'sv_game_folder')}
    for folder in config.values():
        Path(folder).mkdir()
    receipt = base / 'receipt.json'
    config.update(install_pipeline=str(Path(__file__).with_name('W21_install.py').resolve()),
                  production_receipt=str(receipt))
    from W21_runtime import issue_receipt
    seal = hashlib.sha256(inventory.read_bytes()).hexdigest()
    rejected(lambda: issue_receipt(config, install, False, '0' * 64))
    assert not receipt.exists()
    issue_receipt(config, install, False, seal)
    issue_receipt(config, install, False, seal)
    crossover.verify_production(config)
    rejected(lambda: crossover.verify_production(dict(config, compass_profile=True)))
    rejected(lambda: crossover.verify_production(dict(config, sv_game_folder=config['za_game_folder'])))
    issued = receipt.read_bytes()
    receipt.write_text(json.dumps(dict(json.loads(issued), seal='0' * 64)))
    rejected(lambda: crossover.verify_production(config))
    rejected(lambda: issue_receipt(config, install, False, seal))
    receipt.write_bytes(issued)
    asset.write_bytes(b'changed')
    rejected(lambda: crossover.verify_production(config))
    tree = base / 'staged'
    helper = tree / 'helpers' / 'nested'
    helper.mkdir(parents=True)
    (helper / 'tool').write_bytes(b'fixture')
    os.environ['PALDEA_RELEASE_ALLOWLISTS'] = str(base)
    (base / 'macos-app.json').write_text(json.dumps({'helpers':'dir','helpers/nested':'dir','helpers/nested/tool':digest}))
    verify_release.verify_tree(tree, 'macos-app')
    (helper / 'extra').touch()
    rejected(lambda: verify_release.verify_tree(tree, 'macos-app'))
print('Verified gate acceptance, Compass mismatch, changed content and nested helper coverage.')
