"""VT6: ingest ONE (or a few) VX candidate layers without re-checking all of them. VX_candidates.py is not edited.

  python -B VT6_ingest_one.py LAYER [LAYER ...]          static check + delta + ingest of the named layers only
  python -B VT6_ingest_one.py --dry LAYER [LAYER ...]    same, no store write (prints the action VX would take)

Why `VX_candidates.py --ingest` is slow: table() (1) walks every file of all proven mods (proven(), ~279k files),
then for EVERY non-retired layer (27 today) (2) sha256s every file its stage manifest lists (static_check; the sha
cache lives only for one process, so every call re-hashes every stage), (3) walks its roots and byte-compares each
equal-size file with proven (delta/same, filecmp shallow=False), (4) row-merges its registered tables, then (5)
row-merges every path two layers share, twice (commute self-check), and reads the census for families.
The ingest decision per layer uses ONLY (2)-(4) of that layer (check, undeclared proven collisions, merge issues,
non-empty delta); pair conflicts (5) are reported, never gating. So this runs (2)-(4) for the named layers, with a
lazy proven lookup (one stat per path per mod) instead of the 279k-file walk, and writes per-run TSVs under
temp/vx/one/ so the full table's vx5/vx6 TSVs are not overwritten. Same store key as the full run (key_of = path,
size, inode; patched roots hash proven's real-case paths, reproduced here). Full `--ingest` stays the audit run.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VX_candidates as vx  # noqa: E402

OUT = vx.TEMP_DIR / 'one'


class CaseProven(vx.LazyProven):
    """LazyProven returning proven()'s exact path strings (real on-disk case), so patched_root keys match."""
    _dirs = {}

    def get(self, rel):
        for m, r in self.mods:
            p = r / rel
            if p.is_file():
                return m, f'{r.as_posix()}/{self.real(r, rel)}'
        return None

    def real(self, root, rel):
        parts, cur = [], str(root)
        for seg in rel.split('/'):
            names = self._dirs.get(cur)
            if names is None:
                names = self._dirs[cur] = {n.lower(): n for n in os.listdir(cur)}
            seg = names.get(seg.lower(), seg)
            parts.append(seg)
            cur = os.path.join(cur, seg)
        return '/'.join(parts)


def main(argv):
    dry = argv[:1] == ['--dry']
    names = argv[1:] if dry else argv
    if not names:
        raise SystemExit(__doc__)
    reg = json.loads(vx.LIST.read_text(encoding='utf-8'))
    miss = [n for n in names if n not in reg['layers'] or reg['layers'][n].get('retired')]
    if miss:
        raise SystemExit(f'not active layers in VX_candidates.json: {miss}')
    t0 = time.time()
    real_proven = vx.proven
    vx.proven = lambda: (lambda cur: (cur, CaseProven(cur)))(json.loads((vx.VX.ROOT / 'current.json').read_text(encoding='utf-8')))
    sub = dict(reg, layers={n: reg['layers'][n] for n in names})
    tag = '+'.join(names)[:80]
    OUT.mkdir(parents=True, exist_ok=True)
    lst = OUT / f'registry-{tag}.json'
    lst.write_text(json.dumps(sub, indent=1, ensure_ascii=False), encoding='utf-8')
    vx.LIST = lst                                   # only the named layers (rules kept whole)
    vx.TABLE, vx.ROWCONF, vx.TEMP_DIR = OUT / f'cand-{tag}.tsv', OUT / f'rowconf-{tag}.tsv', OUT
    vx.families = lambda ns: {}                     # census scan: report-only, skipped
    real_ingest = vx.ingest
    if dry:
        vx.ingest = lambda name, spec, files, info: Path(f'(dry) {name}@{vx.key_of(files)}')
    vx.VX.log(f'VT6 one-layer ingest start {tag}{" (dry)" if dry else ""}')
    try:
        vx.table(do_ingest=True)
    finally:
        vx.proven, vx.ingest = real_proven, real_ingest
    vx.VX.log(f'VT6 one-layer ingest end {tag}: {time.time() - t0:.0f} s')
    print(f'{time.time() - t0:.0f} s; table {vx.TABLE.as_posix()}')


if __name__ == '__main__':
    main(sys.argv[1:])
