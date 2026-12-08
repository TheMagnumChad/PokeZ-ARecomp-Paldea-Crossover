"""W12: name every member of a Pokemon form pack from the file names its own files reference.

A Violet/Z-A form pack (one per form, e.g. pm0025_00_00) holds the model, meshes, materials,
skeletons, textures, motions (.tranm/.tracm/.traef) and configs, all under
<root>/pmNNNN/pmNNNN_FF_00/. Members are stored by FNV-1a 64 of their full path only, so names are
recovered by scanning decoded members for referenced file names and hashing <folder>/<name>
(plus `../` relative references). Read-only helpers; callers decide where to write.
"""
import re
from pathlib import PurePosixPath

from W9_archive import fnv

NAME = re.compile(rb'[\w\-./]{4,160}\.(?:tr[a-z]{2,8}|bntx|hkx|bin)\b')
ROOT = {'za': 'ik_pokemon/data/', 'violet': 'pokemon/data/'}


def folder(key, stem):
    return f"{ROOT[key]}{stem[:6]}/{stem}/"


def candidates(base, blobs, extra=()):
    names = set(extra)
    for blob in blobs:
        names.update(m.group().decode() for m in NAME.finditer(blob))
    out = {}
    for name in names:
        path = str(PurePosixPath(base.rstrip('/')) / name)
        parts = []
        for part in path.split('/'):
            if part == '..':
                if parts:
                    parts.pop()
            elif part not in ('', '.'):
                parts.append(part)
        path = '/'.join(parts)
        out[fnv(path)] = path
    return out


def name_members(game, key, stem, catalogue_paths):
    """Return {path_or_hash: bytes} for every member of the packs that own the form's catalogue paths."""
    base = folder(key, stem)
    owners = game.owners(catalogue_paths)
    packs = sorted({p for v in owners.values() for p in v if f'{stem}' in p})
    raw = {}
    for pack in packs:
        for member in game.pack_members(pack):
            _, data = game._member(pack, member)
            raw[member] = data
    names = candidates(base, [b for b in raw.values() if b], [PurePosixPath(p).name for p in catalogue_paths])
    for _ in range(2):  # second pass: names referenced from newly named members are already covered
        pass
    named = {}
    for member, data in raw.items():
        named[names.get(member, f'_hash/{member:016x}')] = data
    return packs, named
