"""XR17: the all-species rim bake (XR_rim_geo.build) split into parts that each fit a one-hour slot, plus a merge.
Each folder's masks and trmtr are independent of the other folders (cover stats + templates are global stock data),
so part K builds folders K-1::N of the sorted W12 folder list into private/NAME-pK with XR_rim_geo.build unchanged.
  XR_rim_parts.py part K N NAME   resumable: a part whose manifest exists is skipped; a part folder without its
                                  manifest (killed run) is deleted and rebuilt
  XR_rim_parts.py merge N NAME    reads all N part layers -> private/NAME (files + one manifest); asserts no file is
                                  in two parts and every part is complete; the part folders are kept for the lead
Run under XR_owned.py like the step (same --sub/--w12 bindings), so XR_rim_geo/XR_rim_masks are rebound."""
import hashlib, json, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_rim_geo as G  # noqa: E402
R1 = G.R1


def folders():
    return [p.name for p in sorted(R1.STACK[-1].glob('ik_pokemon/data/pm*/pm*_??_??'))]


def part(k, n, name):
    pn = f'{name}-p{k}'
    out = R1.PRIV / pn
    if (out / f'{pn}.json').is_file():
        print(pn, 'already complete; skipped')
        return
    from XR_w12_postset2 import unview          # junction-safe removal of a killed part (2026-12-04 incident)
    unview(out)
    G.build(pn, folders()[k - 1::n])


def merge(n, name):
    out = R1.PRIV / name
    assert not out.exists(), out
    man, rows = {}, []
    for k in range(1, n + 1):
        pn = f'{name}-p{k}'
        m = json.loads((R1.PRIV / pn / f'{pn}.json').read_text())
        for rel, v in m['files'].items():
            assert rel not in man, ('file in two parts', rel)
            dst = out / 'romfs' / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(R1.PRIV / pn / 'romfs' / rel, dst)
            assert hashlib.sha256(dst.read_bytes()).hexdigest() == v['sha256'], rel
            man[rel] = v
        t = G.OUT / f'{pn}.tsv'
        rows += t.read_text().splitlines()[1:] if t.is_file() else []
        base = m
    mj = json.dumps({**{k: v for k, v in base.items() if k != 'files'}, 'parts': n, 'files': dict(sorted(man.items()))}, indent=0)
    (out / f'{name}.json').write_text(mj)
    (G.OUT / f'{name}.tsv').write_text('folder\tpart\tsize\tcover\tmidtone\tgrad\n' + '\n'.join(rows) + '\n')
    print(name, len(man), 'files from', n, 'parts; sha256', hashlib.sha256(mj.encode()).hexdigest())


if __name__ == '__main__':
    a = sys.argv[1:]
    part(int(a[1]), int(a[2]), a[3]) if a[0] == 'part' else merge(int(a[1]), a[2])
