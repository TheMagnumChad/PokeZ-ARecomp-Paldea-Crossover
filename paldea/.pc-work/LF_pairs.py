"""LF: write D:/Games/Paldea/temp/lf-replacements.txt (old spec -> new -tf22 spec, absolute D: paths, forward slashes)."""
from pathlib import Path

TEMP = Path('D:/Games/Paldea/temp')
LF = TEMP / 'lf'


def main():
    lines = [f'{LF.as_posix()}/W6C_w6c-yng1-a23i-spec.json -> {LF.as_posix()}/W6C_w6c-yng1-is22-spec.json']
    for name in ('jy-ek-a01', 'jy-ek-b01', 'jy-gc-a01'):
        old, new = LF / f'JY_{name}-spec.json', LF / f'JY_{name}-tf22-spec.json'
        if old.exists() and new.exists():
            lines.append(f'{old.as_posix()} -> {new.as_posix()}')
    for row in (LF / 'lf-specs-pairs.txt').read_text(encoding='utf-8').splitlines():
        if '# not generated' not in row:
            lines.append(row.split('  #')[0].strip())
    for chain in ('hd', 'hh', 'hs', 'hl', 'hy', 'hr'):
        for old in sorted((TEMP / 'ir' / chain).glob('*-spec.json')):
            if not old.name.startswith('r'):
                continue
            new = LF / chain / ('q' + old.name[1:])
            if new.exists():
                lines.append(f'{old.as_posix()} -> {new.as_posix()}')
    (TEMP / 'lf-replacements.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(len(lines), 'pairs')


if __name__ == '__main__':
    main()
