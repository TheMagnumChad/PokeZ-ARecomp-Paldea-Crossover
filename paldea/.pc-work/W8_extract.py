"""W8: extract named member files from a title's packs into the private D: riding folder (read-only on romfs).

usage: W8_extract.py <title> <outdir_name> <path> [<path> ...]
       W8_extract.py <title> <outdir_name> --pack <pack name> [...]   (every member of those packs)
Paths are romfs file paths (hashed with FNV-1a 64 like the game's file list). The trpfd maps each
file hash to its pack index; the pack is read from data.trpfs inside the private romfs.bin image and
the member is decoded (stored or Oodle) with the cached decoder. Output stays private on D:.
"""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import DATA, OOZ, span
from extract_romfs import index_romfs
from lod_mod import fnv
import trinity
from sv_source import FIXTURE_ROMFS, selected

IMAGES = {'violet': FIXTURE_ROMFS, 'za': DATA / 'za/romfs.bin'}
OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\riding\extract')


class Title:
    def __init__(self, title):
        self.source = selected() if title == 'sv' else None
        self.image = self.source.romfs if self.source else IMAGES[title]
        entries = {r['path']: (r['offset'], r['size']) for r in index_romfs(self.image)
                   if r['path'] in ('arc/data.trpfd', 'arc/data.trpfs')}
        self.fs_start, self.fs_size = entries['arc/data.trpfs']
        fd_start, fd_size = entries['arc/data.trpfd']
        with self.image.open('rb') as f:
            d = span(f, fd_start, fd_size, 0, self.image.stat().st_size)
            fb = trinity.FB(d)
            root = fb.table(fb.u32(0))
            n, p = fb.vec(root[0])
            self.file_hashes = struct.unpack_from(f'<{n}Q', d, p)
            n2, p2 = fb.vec(root[2])
            idx = []
            for i in range(n2):
                e = p2 + 4 * i
                t = fb.table(e + fb.u32(e))
                idx.append(fb.u64(t[0]) if t and t[0] is not None else 0)
            self.file_pack = dict(zip(self.file_hashes, idx))
            n3, p3 = fb.vec(root[1])
            self.pack_names = []
            for i in range(n3):
                e = p3 + 4 * i
                s = e + fb.u32(e)
                self.pack_names.append(d[s + 4:s + 4 + fb.u32(s)].decode())
            hdr = span(f, self.fs_start, 16, self.fs_start, self.fs_start + self.fs_size)
            root_at = struct.unpack_from('<Q', hdr, 8)[0]
            tail = span(f, self.fs_start + root_at, self.fs_size - root_at, self.fs_start, self.fs_start + self.fs_size)
            fb2 = trinity.FB(tail)
            t = fb2.table(fb2.u32(0))
            nh, hp = fb2.vec(t[0])
            no, op = fb2.vec(t[1])
            hashes = struct.unpack_from(f'<{nh}Q', tail, hp)
            offs = struct.unpack_from(f'<{no}Q', tail, op)
            order = sorted(offs)
            ends = dict(zip(order, order[1:] + [root_at]))
            self.pack_span = {h: (o, ends[o] - o) for h, o in zip(hashes, offs)}
        self.oodle = None

    def pack_bytes(self, index):
        name = self.pack_names[index]
        at, width = self.pack_span[fnv(name)]
        with self.image.open('rb') as f:
            return name, span(f, self.fs_start + at, width, self.fs_start, self.fs_start + self.fs_size)

    def members(self, pack):
        fb = trinity.FB(pack)
        root = fb.u32(0)
        t = fb.table(root)
        nh, hp = fb.vec(t[0])
        nf, fp = fb.vec(t[1])
        for j in range(nf):
            e = fp + 4 * j
            ft = fb.table(e + fb.u32(e))
            comp = struct.unpack_from('<b', pack, ft[1])[0] if len(ft) > 1 and ft[1] else -1
            size = fb.u64(ft[3]) if len(ft) > 3 and ft[3] else 0
            dn, dp = fb.vec(ft[4])
            raw = bytes(pack[dp:dp + dn])
            if comp >= 0 and size and size != dn:
                self.oodle = self.oodle or trinity.Oodle(str(OOZ))
                data = self.oodle.unpack(comp, size, raw)
            else:
                data = raw
            yield fb.u64(hp + 8 * j), data


def main():
    title, outname = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]
    t = Title(title)
    out = (t.source.cache(OUT, 'violet') if t.source else OUT / title) / outname
    out.mkdir(parents=True, exist_ok=True)
    if args and args[0] == '--pack':
        for name in args[1:]:
            idx = t.pack_names.index(name)
            _, pack = t.pack_bytes(idx)
            for h, data in t.members(pack):
                (out / f'{h:016x}.bin').write_bytes(data)
                print(f'{name} member {h:016x} {len(data)}')
        return
    for path in args:
        h = fnv(path)
        if h not in t.file_pack:
            print('absent', path)
            continue
        name, pack = t.pack_bytes(t.file_pack[h])
        for mh, data in t.members(pack):
            if mh == h:
                dest = out / path.replace('/', '__')
                dest.write_bytes(data)
                print('ok', path, len(data), 'pack', name)
                break
        else:
            print('not in its pack', path, name)


if __name__ == '__main__':
    main()
