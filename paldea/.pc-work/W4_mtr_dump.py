"""W4 (Claude-2): read-only: resolve a .trmtr in Z-A or Violet and dump it as JSON via the toolkit schema.
Usage: W4_mtr_dump.py za|violet <path.trmtr> <out.json>"""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from W4_streaming_tree import resolve, ZA, donor_image
from probe_world_resources import _Budget
import W12_env
zm, _ = W12_env.toolkit()
SCHEMAS = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\schemas\tree\trinity')

def dump(game, path, out):
    body = resolve(ZA if game == 'za' else donor_image(), [path], _Budget())[path]
    ext = Path(path).suffix[1:]
    with tempfile.TemporaryDirectory(dir=r'D:\Games\Paldea\temp') as td:
        src = Path(td) / ('a.' + ext)
        src.write_bytes(bytes(body))
        data = json.loads(zm.to_json(str(src), str(SCHEMAS / (ext + '.fbs'))))
    Path(out).write_text(json.dumps(data, indent=1))
    return data

if __name__ == '__main__':
    dump(*sys.argv[1:4])
