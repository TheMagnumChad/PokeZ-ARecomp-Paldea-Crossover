"""W4 (Claude-2): enumerate Violet's per-place streaming scenes
world/scene/parts/field/unity_output/<code>_<edition>_<nn>_field_<kind>_/<same>.trscn
by hashing candidate names against the pack directory. Read-only; writes the list to D:."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import _Budget, DATA
from violet_scene_dependencies import archive_members, fnv

from sv_source import fixture_or_selected
OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\claude2\W4-violet-streaming-census-01.json')
CODES = ([f'a{i:02}' for i in range(1, 41)] + [f'c{i:02}' for i in range(1, 9)] + [f't{i:02}' for i in range(1, 16)]
         + [f'd{i:02}' for i in range(1, 16)] + [f'w{i:02}' for i in range(1, 30)] + [f'su{i}' for i in (1, 2)]
         + [f'p{i:02}' for i in range(1, 10)] + [f'l{i:02}' for i in range(1, 10)] + [f'b{i:02}' for i in range(1, 12)])
EDITIONS = ('both', 'scarlet', 'violet', 'common', 'sv')
KINDS = ('field_resident', 'field_streaming_xxs', 'field_streaming_xs', 'field_streaming_s', 'field_streaming_m',
         'field_streaming_l', 'field_streaming_xl', 'field_streaming_xxl', 'field_clod_streaming_m',
         'field_clod_far_streaming_m', 'field_clod_streaming_l', 'field_clod_far_streaming_l')


def path(name):
    return f'world/scene/parts/field/unity_output/{name}_/{name}_0.trscn'


def find_scenes(source, codes=CODES):
    cands = {}
    editions = ('both', source.edition, 'common', 'sv') if source.game else EDITIONS
    for code in codes:
        for ed in editions:
            for nn in range(1, 13):
                for kind in KINDS:
                    name = f'{code}_{ed}_{nn:02}_{kind}'
                    cands[fnv(path(name))] = name
    image = source.romfs
    hits = archive_members(image, image.stat().st_size, set(cands), _Budget())
    return sorted(cands[k] for k, owners in hits.items() if owners), len(cands)


def main():
    source = fixture_or_selected()
    found, count = find_scenes(source)
    destination = source.cache(OUT.parent, '.') / OUT.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(found, indent=0))
    places = sorted({'_'.join(n.split('_')[:3]) for n in found})
    print(json.dumps({'candidates': count, 'scenes_found': len(found), 'places': places}, indent=0))


if __name__ == '__main__':
    main()
