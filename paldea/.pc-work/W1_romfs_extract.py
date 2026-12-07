"""W1 child (static, read-only): extract named RomFS files (by path, packed or loose) to a private D: folder.
usage: W1_romfs_extract.py <out_dir> <romfs path>..."""
import sys
from pathlib import Path
from time import monotonic

from za_native_driver_reference import Archive, INPUT, _Budget, archive_members, fnv, index_romfs, source_stamp
from violet_scene_room_family import read_member


def main(out_dir, paths):
    image = INPUT / 'za/romfs.bin'
    stamp, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 90
    keys = {fnv(p): p for p in paths}
    owners = archive_members(image, stamp[0], set(keys), budget)
    loose = {row['path']: row for row in index_romfs(image) if row['path'] in paths}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        for key, path in keys.items():
            packs = owners.get(key) or []
            data, how = None, 'missing'
            if packs:
                entry, data, refused = read_member(archive, packs[0], key, 64 << 20)
                how = f'{packs[0]} {refused or "ok"}'
            elif path in loose:
                row = loose[path]
                stream.seek(row['offset']); data = stream.read(row['size']); how = 'loose'
            if data:
                (out / path.replace('/', '__')).write_bytes(data)
            print(path, how, len(data) if data else 0)
    if source_stamp(image) != stamp:
        raise ValueError('romfs changed during the read')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
