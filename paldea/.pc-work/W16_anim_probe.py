"""W16: read-only probe of the Z-A chara_anime Pokemon catalogue and one species record.

The wild_single preloader (main 0x76d044) loads this catalogue first; SV-only species need an entry
before their AI actions can play motions. Writes only under D:/.../private/w16. No game, no lock.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9_archive  # noqa: E402
from W9_archive import Game  # noqa: E402
from W9_flat import Schema  # noqa: E402
from W16_flatwalk import Walk  # noqa: E402

OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w16')
W9_archive.OUT = OUT
CAT = 'param_chr/catalog/bin/sources/flatbuffers/character/anime/chara_anime.data/poke.bin'
BASE = 'param_chr/data/character/anime/chara_anime/'


def main():
    paths = [CAT] + [f'{BASE}{s}{e}' for s in ('0001_00_00', '0661_00_00', '0025_00_00') for e in ('.bin', '.bfbs')]
    with Game('za') as game:
        manifest = game.dump(paths, sub='files')
    cat = Walk((OUT / 'za/files' / CAT).read_bytes()).root()
    stems = cat.get('f0') if isinstance(cat, dict) else None
    report = {'manifest': manifest, 'catalogue_stems': len(stems) if isinstance(stems, list) else cat}
    bfbs = OUT / 'za/files' / (BASE + '0001_00_00.bfbs')
    if bfbs.exists():
        schema = Schema(bfbs.read_bytes())
        (OUT / 'za/chara_anime.fbs.txt').write_text(schema.describe(), encoding='utf-8')
        for stem in ('0001_00_00', '0661_00_00'):
            path = OUT / 'za/files' / (BASE + stem + '.bin')
            if path.exists():
                (OUT / f'za/chara_anime-{stem}.json').write_text(
                    json.dumps(schema.decode(path.read_bytes()), indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, indent=1)[:3000])


if __name__ == '__main__':
    main()
