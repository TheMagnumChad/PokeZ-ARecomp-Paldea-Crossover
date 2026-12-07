"""XW: which whole-file tables do stages ship, and which does the release single-holder/merge path cover? (static)
Walks every top-level stage folder under private/ (junctions and symlinks NOT followed), finds each romfs tree and
lists the table files under ik_event/bin, world/ik_data, world/exl, ik_data and param_chr/data (whole-file tables: one copy wins).
Per logical path: the stages that ship it, how many distinct sizes (a cheap lower bound on distinct versions), and
what W21 does with it today:
  merged   W21_tables.TABLES (NPC placement/spawner/template, pokemon_data, system flags) and spawn_tables()
  registry field_scene_area_array.bin (combine_registry)
  trigger  ik_event/bin/trigger/** (composed only with XW_trigger_install.patch)
  none     mounted as a whole file per stage: first mod by name wins, the rest are lost silently
Writes D:/Games/Paldea/temp/xw/r33/table-census.json and a per-directory summary on stdout.
  XW_table_census.py [private dir]"""
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
ROOTS = ('ik_event/bin', 'world/ik_data', 'world/exl', 'ik_data', 'param_chr/data')
OUT = Path('D:/Games/Paldea/temp/xw/r33')


def linked(p):
    return os.path.islink(p) or (hasattr(os.path, 'isjunction') and os.path.isjunction(p))


def romfs_trees(private):
    """(stage, romfs dir) pairs; descent stops at each romfs dir; links not followed; variants skipped."""
    stack = [(private / d.name, d.name) for d in os.scandir(private) if d.is_dir(follow_symlinks=False)
             and not linked(d.path)]
    while stack:
        path, stage = stack.pop()
        try:
            entries = list(os.scandir(path))
        except OSError:
            continue
        for e in entries:
            if not e.is_dir(follow_symlinks=False) or linked(e.path) or e.name == 'variants':
                continue
            if e.name == 'romfs':
                yield stage, Path(e.path)
            else:
                stack.append((Path(e.path), stage))


def stage_name(private, romfs):
    rel = romfs.relative_to(private).as_posix()
    return rel.split('/romfs')[0].split('/mods/')[0]


def classify(logical, merged, spawns):
    if logical in merged or logical in spawns:
        return 'merged'
    if logical.endswith('field_scene_area_array.bin'):
        return 'registry'
    if logical.startswith('ik_event/bin/trigger/'):
        return 'trigger'
    return 'none'


def main(private):
    import W21_tables
    from W21_runtime import spawn_tables
    merged, spawns = set(W21_tables.TABLES), set(spawn_tables())
    holders = defaultdict(dict)   # logical -> {stage: size}
    trees = 0
    for _, romfs in romfs_trees(private):
        trees += 1
        stage = stage_name(private, romfs)
        for root in ROOTS:
            base = romfs / root
            if not base.is_dir() or linked(str(base)):
                continue
            for top, dirs, files in os.walk(base, followlinks=False):
                dirs[:] = [d for d in dirs if not linked(os.path.join(top, d))]
                for f in files:
                    if f.endswith('.bin'):
                        p = os.path.join(top, f)
                        holders[Path(p).relative_to(romfs).as_posix()][stage] = os.path.getsize('\\\\?\\' + os.path.abspath(p))
    rows = []
    for logical, st in holders.items():
        rows.append({'table': logical, 'stages': len(st), 'sizes': len(set(st.values())),
                     'covered': classify(logical, merged, spawns), 'stage_list': sorted(st)})
    rows.sort(key=lambda r: (-r['stages'], r['table']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'table-census.json').write_text(json.dumps({'romfs_trees': trees, 'tables': rows}, indent=1),
                                           encoding='utf-8')
    by_dir = defaultdict(lambda: [0, 0, 0, set()])
    for r in rows:
        if r['stages'] < 2:
            continue
        key = (r['covered'], '/'.join(r['table'].split('/')[:4]))
        d = by_dir[key]
        d[0] += 1
        d[1] = max(d[1], r['stages'])
        d[2] += r['sizes'] > 1
        d[3].update(r['stage_list'])
    print('romfs trees', trees, 'tables', len(rows), 'shipped by 2+ stages', sum(r['stages'] > 1 for r in rows))
    for (cov, d), (n, mx, diff, sts) in sorted(by_dir.items(), key=lambda kv: (kv[0][0], -len(kv[1][3]))):
        print(f'{cov:8} {d:60} tables {n:4}  differing {diff:4}  max holders {mx:4}  stages {len(sts)}')


if __name__ == '__main__':
    main(Path(sys.argv[1]) if sys.argv[1:] else PRIVATE)
