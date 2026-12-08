"""W9 (boss battles): read-only member extractor for the private Z-A and Violet romfs images.

Resolves exact resource paths by FNV-1a 64 against the pack directory, decodes the member
(stored or Oodle) and writes it under the private D: staging area. Can also decode every
member of one named pack (members keep their hash names unless a candidate path matches).

No game launch, no lock, no saves, nothing written outside D:/Games/Paldea/.../private/w9.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_dependencies import Archive, DATA, _Budget, archive_members, fnv  # noqa: E402
from sv_source import FIXTURE_ROMFS, PRIVATE, selected

IMAGES = {'za': DATA / 'za/romfs.bin', 'violet': FIXTURE_ROMFS}
OUT = PRIVATE / 'w9'


def _budget(seconds=600):
    budget = _Budget()
    budget.deadline = monotonic() + seconds
    return budget


def _safe(path):
    path = path.replace('\\', '/')
    if '..' in path.split('/') or path.startswith('/'):
        raise ValueError('unsafe_member_path')
    return path


class Game:
    """One open romfs image. Use as a context manager."""

    def __init__(self, key, *, source=None, output=None, image=None):
        self.source = (source or selected()) if key == 'sv' else None
        self.key = self.source.edition if self.source else key
        self.image = self.source.romfs if self.source else (image or IMAGES[key])
        base = OUT if output is None else output
        self.output = self.source.cache(base, 'violet') if self.source else base / self.key
        self.size = self.image.stat().st_size

    def __enter__(self):
        archive = self.image / 'arc/data.trpfs' if self.image.is_dir() else self.image
        self.stream = archive.open('rb')
        self.budget = _budget()
        self.archive = Archive(self.image, self.stream, self.budget)
        # Allow large table packs; total read bound is per instance.
        self.archive.total_read = -10 ** 12
        return self

    def __exit__(self, *exc):
        self.stream.close()

    def owners(self, paths):
        wanted = {fnv(p): p for p in paths}
        hits = archive_members(self.image, self.size, set(wanted), self.budget)
        return {wanted[k]: v for k, v in hits.items()}

    def read(self, path, pack=None):
        """Return decoded bytes of one exact path, or None when the directory has no such member."""
        if pack is None:
            owners = self.owners([path])[path]
            if not owners:
                return None
            pack = owners[0]
        _, payload = self._member(pack, fnv(path))
        return payload

    def owner_for_hash(self, key):
        owners = archive_members(self.image, self.size, {key}, self.budget)[key]
        if len(owners) != 1:
            raise ValueError(f'Expected one {self.key} owner for member {key:016x}, got {owners}')
        return owners[0]

    def read_hash(self, key):
        return self._member(self.owner_for_hash(key), key)[1]

    def read_required(self, path):
        key = fnv(path)
        body = self._member(self.owner_for_hash(key), key)[1]
        if body is None:
            raise ValueError(f'Could not decode {self.key} member {path}')
        return body

    def _member(self, pack, key):
        offset, width = self.archive.packs[fnv(pack)]
        entry, payload = self.archive.member(pack, key, decode=True)
        return entry, None if payload is None else bytes(payload)

    def pack_members(self, pack):
        _, _, members = self.archive.read_pack(pack, maximum_width=1 << 31)
        return list(members)

    def dump(self, paths, sub='files'):
        """Write each found path under OUT/<game>/<sub>/<path>. Returns a manifest."""
        manifest = {}
        owners = self.owners(paths)
        for path in paths:
            packs = owners.get(path) or []
            if not packs:
                manifest[path] = None
                continue
            data = self.read(path, packs[0])
            if data is None:
                manifest[path] = {'pack': packs[0], 'decoded': False}
                continue
            dest = self.output / sub / _safe(path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            manifest[path] = {'pack': packs[0], 'bytes': len(data),
                              'sha256': hashlib.sha256(data).hexdigest()}
        return manifest

    def dump_pack(self, pack, candidates=()):
        """Decode every member of one pack; name members whose hash matches a candidate path."""
        names = {fnv(c): c for c in candidates}
        out = {}
        for key in self.pack_members(pack):
            _, data = self._member(pack, key)
            name = names.get(key, f'_hash/{key:016x}')
            if data is None:
                out[name] = None
                continue
            dest = self.output / 'packs' / _safe(pack.removeprefix('arc/')) / _safe(name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            out[name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                         'bfbs': data[4:8] == b'BFBS'}
        return out


def main(argv):
    """Usage: W9_archive.py <za|sv|violet> <path-list.txt> [manifest-name]"""
    key, listing = argv[1], Path(argv[2])
    name = argv[3] if len(argv) > 3 else listing.stem
    paths = [p.strip() for p in listing.read_text(encoding='utf-8').splitlines()
             if p.strip() and not p.startswith('#')]
    with Game(key) as game:
        manifest = game.dump(paths)
    dest = game.output / f'{name}-manifest.json'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    found = sum(1 for v in manifest.values() if v)
    print(json.dumps({'game': key, 'requested': len(paths), 'found': found, 'manifest': str(dest)}))


if __name__ == '__main__':
    main(sys.argv)
