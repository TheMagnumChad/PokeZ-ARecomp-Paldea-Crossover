"""TR-W17 adapter (lead thread) for run_unified_za_qa's LAYERS signature (value, data).

'probe': copies the W17 label probe mod (manifest SHA-256 and every file checked) into data/mods/.
'hyperspace' / 'lumiose' / 'region': W12's w12-sv-pokemon mount first, then W17_mount.mount(data, value)."""
from hashlib import sha256
import json
from pathlib import Path
import shutil

PROBE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w17\probe')
PROBE_MANIFEST_SHA = 'c31996e6e7b79bf88cc036a82cd959e3bdcd49e53beb8859f4a71da2cf52f498'


def mount(value, data):
    data = Path(data)
    if value == 'probe':
        raw = (PROBE / 'probe-manifest.json').read_bytes()
        if sha256(raw).hexdigest() != PROBE_MANIFEST_SHA:
            raise ValueError('W17 probe manifest changed')
        manifest = json.loads(raw)
        mod = manifest['mod']
        for row in manifest['files']:
            source = PROBE / 'mods' / mod / 'romfs' / row['logical_path']
            body = source.read_bytes()
            if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
                raise ValueError('W17 probe file changed')
            target = data / 'mods' / mod / 'romfs' / row['logical_path']
            if target.exists():
                raise ValueError('W17 probe already mounted')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        return {'mode': 'w17', 'value': value, 'files': len(manifest['files'])}
    if value not in ('hyperspace', 'lumiose', 'region'):
        raise ValueError('Expected probe, hyperspace, lumiose or region')
    import za_w12_for_w17
    w12 = za_w12_for_w17.mount(data)
    import W17_mount
    return {'mode': 'w17', 'value': value, 'w12': w12, 'w17': W17_mount.mount(data, value)}
