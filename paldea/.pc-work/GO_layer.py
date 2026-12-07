"""GO2: the Pokédex layer on the current stack, for GO_run.py. Static module: no game, no lock, no saves.

mount(value, data):   W12 -02 + W17 (W17_w12_02) + the GE texture delta + W16 EZ-v6-01 + the 1,958-row W7 table
habitat(value, data): the same with CT's -03 habitat supplement (CT_dex_distribution) in place of plain W17
Every source is an existing sealed stage, pinned by manifest SHA-256 and only read (GE files are hard-linked).
"""
from hashlib import sha256
import json
import os
from pathlib import Path

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
GE = PRIVATE / 'GI2/ge-delta-01'
GE_SHA = 'aafbcba11faa7faad7b90652cbd7a53cae2a83e395ccd4f3c0bdb85ed03068dc'
EZ = PRIVATE / 'w16/EZ-v6-01'
EZ_SHA = 'ee83dab4440c9bb60f2829d4a236bafae73be53ae727a78afaef62f199104688'
FLAGS = PRIVATE / 'claude2/MH15/w7-final-01'
FLAGS_SHA = '3734cbc733e02cd265a23e7a38e1e06864ef4b9e37da766f83e7a6a8365f6a80'
TABLE_SHA = '074342a3aa666715c5375a6904cfc682ea98ef1bb55c59e31441797f118ffbf6'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, pin):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == pin, f'Changed stage file: {path}')
    return raw


def ge_files():
    rows = json.loads(pinned(GE / 'overlay-manifest.json', GE_SHA))['files']
    for row in rows:
        pinned(GE / row['relative_file'], row['sha256'])
    return rows


def flag_table():
    manifest = json.loads(pinned(FLAGS / 'manifest.json', FLAGS_SHA))
    payload = pinned(FLAGS / manifest['layer_file'], TABLE_SHA)
    require(manifest['overlay_sha256'] == TABLE_SHA and manifest['system_flag_rows'] == 1958,
            'Unexpected final W7 table')
    return manifest, payload


def ez_module():
    os.environ.setdefault('W16_OVERLAY', EZ.as_posix())
    import W16_mount
    require(W16_mount.OVERLAY.resolve() == EZ.resolve(), 'W16_OVERLAY does not select EZ-v6-01')
    pinned(EZ / 'overlay-manifest.json', EZ_SHA)
    return W16_mount


def add_stack(data):
    data = Path(data)
    w12 = data / 'mods/w12-sv-pokemon'
    require(w12.is_dir(), 'Mount W12 first')
    rows = ge_files()
    for row in rows:
        target = w12 / row['relative_file']
        require(not target.exists(), f'W12 already carries a GE file: {row["logical_path"]}')
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(GE / row['relative_file'], target)
    _, ez = ez_module().mount(data)
    import AJ_W7_sv_registration_boot as aj
    manifest, payload = flag_table()
    aj.mount(data, manifest, payload)
    return {'ge_files': len(rows), 'w16': ez, 'system_flag_rows': manifest['system_flag_rows']}


def mount(value, data):
    import W17_w12_02
    result = W17_w12_02.mount(value, data)
    result['go_stack'] = add_stack(data)
    return result


def habitat(value, data):
    import CT_dex_distribution
    result = CT_dex_distribution.mount(value, data)
    result['go_stack'] = add_stack(data)
    return result
