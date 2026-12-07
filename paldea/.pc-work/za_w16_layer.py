"""TR-W16-1 adapter (lead thread): mounts W16's behavior overlays through run_unified_za_qa's LAYERS signature.

mount(value, data): value 'probe' copies the W16 probe mod (Fletchling 661-0 Warlike, manifest SHA-256 checked) into
data/mods/; value 'full' calls W16_mount.mount(data) (verify + copy). Copies only, into a fresh private QA data dir."""
from hashlib import sha256
import json
from pathlib import Path
import shutil

PROBE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w16\probe')
PROBE_MANIFEST_SHA = '4b3b8b06d0d41f4d398e9e6660240ea497387db8fb7565751470dd64e78e5d88'


def mount(value, data):
    data = Path(data)
    if value == 'full':
        import W16_mount
        rows, report = W16_mount.mount(data)
        return {'mode': 'w16', 'value': value, 'files': len(rows), 'report': report}
    if value != 'probe':
        raise ValueError('Expected probe or full')
    manifest_bytes = (PROBE / 'overlay-manifest.json').read_bytes()
    if sha256(manifest_bytes).hexdigest() != PROBE_MANIFEST_SHA:
        raise ValueError('W16 probe manifest changed')
    manifest = json.loads(manifest_bytes)
    for row in manifest['files']:
        body = (PROBE / row['relative_file']).read_bytes()
        if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
            raise ValueError('W16 probe file changed')
        target = data / row['relative_file']
        if target.exists():
            raise ValueError('W16 probe already mounted')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PROBE / row['relative_file'], target)
    return {'mode': 'w16', 'value': value, 'files': len(manifest['files'])}
