"""W17: set the displayed Pokédex number (personal_array slot 2) through the toolkit's flatc round trip.

Used by W17_mount.py only when a row to number does not store slot 2 (flatc writes it with
--force-defaults). Run with W12_env.PYTHON (Blender's Python, which the toolkit needs).
Usage: W17_personal.py <src personal_array.bin> <dst personal_array.bin> <numbers.json>
numbers.json: [[dev, form, number], ...]. Writes only <dst>. No game, no lock, no saves.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402

SCHEMA = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\schemas\tree\pokedocs\za_personal.fbs')


def main(src, dst, numbers):
    zm, _ = W12_env.toolkit()
    data = json.loads(zm.to_json(src, str(SCHEMA)))
    want = {(d, f): n for d, f, n in json.loads(Path(numbers).read_text(encoding='utf-8'))}
    done = 0
    for row in data['entries']:
        key = (row['species']['species_index'], row['species']['species_form'])
        if key in want:
            if 'dex' in row and isinstance(row['dex'], dict):   # toolkit's own PokeDocs schema
                row['dex']['index'] = want[key]
            else:
                row['f2'] = want[key]
            done += 1
    if done != len(want):
        raise SystemExit(f'only {done} of {len(want)} rows found')
    zm.from_json(json.dumps(data), str(SCHEMA), dst)
    print(json.dumps({'numbered_rows': done, 'out': dst}))


if __name__ == '__main__':
    main(*sys.argv[1:4])
