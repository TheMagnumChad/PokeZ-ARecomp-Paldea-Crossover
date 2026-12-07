"""XR: materialize CJ's cj-w12-cries-02 banks (CJ_cries.assemble(), unchanged) into a new private VH layer with a
VH-format manifest, for mounting on the Nemona teaser. CJ's stage is not modified. Writes only under private/.
Usage (BX_SV_FIXTURE=1 as CJ's own spec): XR_cry_layer.py NAME"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import CJ_cries as cries  # noqa: E402

name = sys.argv[1]
root = Path('D:/Games/Paldea/pc-agent-20261114/private') / name
assert not root.exists(), root
banks, mapping = cries.assemble()
man = {}
for rel, body in banks.items():
    dst = root / 'romfs' / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(body)
    man[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
(root / (name + '.json')).write_text(json.dumps({'source': 'CJ_cries.assemble (cj-w12-cries-02)', 'files': man}, indent=1))
print(root / (name + '.json'), {k: v['bytes'] for k, v in man.items()})
