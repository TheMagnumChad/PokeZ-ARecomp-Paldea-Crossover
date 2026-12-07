"""Install Cortondo prop resources from the selected local SV archive into private staging."""
from pathlib import Path

from FO_refcheck import references, candidates
from W9_archive import Game
from sv_source import selected

NAME = 'objects_un_t03gym_oliveball01'
BASE = f'field_graphic/terrain_model/{NAME}/{NAME}'
ROOT = Path('D:/Games/Paldea/temp/hi/romfs')


def install(source):
    files = {}
    pending = [BASE + '.trmdl', BASE + '_col.trcol']
    with Game('sv', source=source) as game:
        while pending:
            path = pending.pop()
            if path in files:
                continue
            raw = game.read_required(path)
            files[path] = raw
            for ref in references(path, raw):
                options = candidates(path, ref)
                owners = game.owners(options)
                match = next((p for p in options if owners.get(p)), None)
                if match is None:
                    raise ValueError(f'{path} references missing {ref}')
                pending.append(match)
    for path, raw in files.items():
        dest = (ROOT / path).resolve()
        dest.relative_to(ROOT.resolve())
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    return len(files)


if __name__ == '__main__':
    print(install(selected()))
