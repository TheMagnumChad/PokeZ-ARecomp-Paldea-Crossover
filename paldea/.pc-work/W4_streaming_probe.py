"""W4 (Claude-2): read-only census of Z-A and Violet streaming/LOD pack names (trpfd pack-name table).
Writes D: private/claude2/W4-streaming-packs-01.json. No game launch, no lock."""
import json, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import DATA, _Budget, _Reader, index_romfs, span, vector
from verify_za_wild_spawn_tables import IMAGE as ZA

from sv_source import fixture_or_selected

SOURCE = fixture_or_selected()
OUT = SOURCE.workspace(Path(r'D:\Games\Paldea\pc-agent-20261114\private\claude2')) / 'W4-streaming-packs-01.json'
KEY = re.compile(r'stream|clod|lod|far|impostor|sector|cell|unity_output|ins_|_env_|terrain', re.I)


def pack_names(image):
    budget = _Budget()
    entry = next(r for r in index_romfs(image) if r['path'] == 'arc/data.trpfd')
    with image.open('rb') as s:
        data = span(s, entry['offset'], entry['size'], 0, image.stat().st_size)
    d = _Reader(memoryview(data), budget)
    n, at = vector(d.root, 1, 4)
    return [d.raw_string(d.indirect(at + i * 4)).decode('utf-8') for i in range(n)]


def main():
    out = {}
    for game, image in (('za', ZA), (SOURCE.edition, SOURCE.romfs)):
        names = pack_names(image)
        hit = sorted(n for n in names if KEY.search(n))
        out[game] = {'packs': len(names), 'matched': len(hit), 'names': hit}
        print(game, len(names), len(hit))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=0))


if __name__ == '__main__':
    main()
