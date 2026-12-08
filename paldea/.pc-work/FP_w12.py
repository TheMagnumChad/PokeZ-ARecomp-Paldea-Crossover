"""Complete material texture references in a private hard-linked W12 revision."""
import os
from pathlib import Path

from FO_refcheck import candidates, check, default_stock, layers_from_roots
from W9_archive import Game
from sv_source import PRIVATE, fixture_or_selected
import violet_scene_dependencies as decoder

SOURCE = PRIVATE / "w12/mods/w12-sv-pokemon-02/romfs"
PRIOR = PRIVATE / "FP/w12/romfs"
REVISION = PRIVATE / "GE/w12/romfs"


def missing_textures(source, known=()):
    """`known`: logical paths outside `source` that also satisfy a reference."""
    files, _ = layers_from_roots([source])
    stock = default_stock()
    report = check(files, stock)
    textures = {}
    for row in report["rows"]:
        material = Path(row["referrer"])
        for name in row["missing"]:
            if any(c in known for c in candidates(row["referrer"], name)):
                continue
            if material.suffix != ".trmtr" or not name.endswith(".bntx"):
                raise ValueError((material, name))
            rel = Path(os.path.normpath(material.parent / name))
            if not rel.is_relative_to("ik_pokemon/data") or rel.drive:
                raise ValueError((material, name))
            textures[rel.as_posix().removeprefix("ik_")] = rel

    return textures


def recover(source, destination, known=()):
    textures = missing_textures(source, known)
    if not textures:
        return
    decoder.MAX_BYTES = 64 * 1024 * 1024
    with Game("sv", source=fixture_or_selected()) as game:
        owners = game.owners(textures)
        for path, rel in textures.items():
            pack, = owners[path]
            body = game.read(path, pack=pack)
            if not body or not body.startswith(b"BNTX"):
                raise ValueError(path)
            dest = destination / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                if dest.read_bytes() != body:
                    raise ValueError(dest)
            else:
                # An interrupted write must not leave a truncated texture that then counts as present.
                temporary = dest.with_name(dest.name + ".tmp")
                temporary.write_bytes(body)
                temporary.replace(dest)
    print(len(textures), "textures recovered")


def stage():
    files, _ = layers_from_roots([SOURCE, PRIOR])
    for rel, source in files.items():
        target = REVISION / rel
        if target.exists():
            if not target.samefile(source):
                raise ValueError(target)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
    recover(REVISION, REVISION)


if __name__ == "__main__":
    stage()
