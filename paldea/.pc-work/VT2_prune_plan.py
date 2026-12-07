"""VT2 prune plan: reachability that also follows CODE, not just spec text.

Why (2026-12-03): the VT plan kept only what spec text, release/MH records and the root records of named stages
mentioned. Build code opens paths it composes itself (VH_nemona.py and its frozen copies in temp/vh/snap-*:
W24 / 'chars2'; W21_runtime.py, EC_*.py: PRIVATE / 'w24/chars2'), so private/w24/chars2 looked unreachable and
VR_prune deleted it under a live Nemona build.

Model here: a dir is reachable if any of these name it, then closure through the records (json/txt/md, depth <= 2)
of every reached dir:
  specs in lead-q2.txt + held-*.txt; string constants (path segments) of every .py in .pc-work, temp/vh, temp/vq,
  shared-build and each queued spec's own folder; data records (shared-build/*.json, snapshot.json, vq-key.json);
  KS release layers, MH manifests, launcher .cmd; temp/vq-prune-keep.txt (ancestors and descendants of each path).
QA runs stay only when used as an input (path into the run, exact JSON value, keep list, newest two, live).
Uncertain items (prose-only mentions, lineage prefix matches, unrevisioned stages, setup copies, fresh dirs) go
to the ask-first file, never the plan.

  python VT2_prune_plan.py plan                  # writes temp/vt2-plan.tsv + temp/vt2-ask-first.tsv (read-only)
  python VT2_prune_plan.py dry   [--ask]         # VR_prune dry run of the plan (or the ask file) with this model
  python VT2_prune_plan.py execute [--ask]       # VR_prune --execute (idle + shared lock) with this model
"""
import ast
import collections
import re
import sys
import time
from pathlib import Path

import VR_prune as vr

T, ROOT, PRIVATE, WS = Path(vr.TEMP), vr.ROOT, vr.PRIVATE, Path(vr.WS)
KEEP_LIST = T / "vq-prune-keep.txt"
PLAN, ASK = T / "vt2-plan.tsv", T / "vt2-ask-first.tsv"
vr.INDEX = T / "vt2-index.sqlite"   # fresh census (vt-census.py ROOT DB); joint_freed reads it
SPLIT = re.compile(r"[/\\]+")
ALLOW_ASK = False                   # set by --ask: ask-first items may then be pruned


def spec_paths():
    lists = [T / "lead-q2.txt", *sorted(T.glob("held-*.txt"))]
    out = []
    for path in lists:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip().lstrip("﻿").strip('"').strip("'")
            if line.casefold().endswith(".json"):
                p = Path(line)
                if not p.is_absolute():
                    p = WS.parent / (Path(*p.parts[1:]) if p.parts[:2] == ("Paldea", ".pc-work") else p)
                out.append(p)
    return out


def code_files(specs):
    files = set(WS.glob("*.py"))
    for base in (T / "vh", T / "vq", ROOT / "shared-build", ROOT / "PokeZ-ARecomp-Paldea-Crossover" / "tools"):
        if base.is_dir():
            files.update(base.rglob("*.py"))
    files.update(f for s in specs if s.parent.is_dir() for f in s.parent.glob("*.py"))
    return files


def strings_of(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        return [n.value for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    except (SyntaxError, ValueError):
        return re.findall(r"""['"]([^'"\n]{1,300})['"]""", text)


def code_refs(files):
    """(segments, into, prefixes): every path segment in code string constants; segments followed by more path
    (a path INTO that dir) or right after unified-za-qa/runs; f-string label prefixes like 'chars3g-rel-'."""
    segs, into, prefixes = set(), set(), set()
    for f in files:
        for s in strings_of(f):
            if len(s) > 400:
                continue
            parts = [p for p in SPLIT.split(s.casefold().strip())]
            for i, p in enumerate(parts):
                if not p:
                    continue
                segs.add(p)
                if i + 1 < len(parts) and parts[i + 1] or i and parts[i - 1] in vr.RUNS:
                    into.add(p)
            last = parts[-1]
            if len(last) >= 5 and last[-1] in "-_" and vr.TOKEN.fullmatch(last):
                prefixes.add(last)
    return segs, into, prefixes


def keep_paths():
    out = []
    for line in KEEP_LIST.read_text(encoding="utf-8-sig").splitlines():
        line = line.split(" (")[0].strip()
        if line and not line.startswith("#"):
            out.append(Path(line).as_posix().casefold())
    return out


class Model:
    """Everything that keeps a dir; built once per plan/dry/execute so execution rechecks the same rules."""

    def __init__(self, cands):
        self.specs = spec_paths()
        self.missing = [s.as_posix() for s in self.specs if not s.is_file()]
        texts = [s.read_text(encoding="utf-8-sig", errors="replace").casefold() for s in self.specs if s.is_file()]
        self.refs = {t for text in texts for t in vr.TOKEN.findall(text)}
        runs = {d.name.casefold() for r in vr.RUNS if (PRIVATE / r).is_dir()
                for d in sorted((PRIVATE / r).iterdir(), key=lambda d: d.stat().st_mtime)[-2:]}
        runs |= {vr.LIVE} | {a or b for text in texts for a, b in vr.RUN_INPUT.findall(text)}
        active = T / "native-test-active.json"
        records = [WS / "KS_release_layers.md", *WS.glob("MH_mh-*manifest*.json"), *ROOT.glob("*.cmd"),
                   *ROOT.glob("*/*.cmd"), *(ROOT / "shared-build").glob("*.json"), active,
                   *(T / "vh").glob("snap-*/snapshot.json"), *T.glob("**/vq-key.json")]
        for r in records:
            self.refs.update(vr.tokens_of(r))
        if active.is_file():
            runs.update(vr.tokens_of(active))
        segs, into, self.prefixes = code_refs(code_files(self.specs))
        self.code = segs
        self.refs |= segs
        runs |= into
        self.keep = keep_paths()
        self.prose = {t for f in WS.glob("*.md") for t in vr.tokens_of(f)}
        # closure through the records of every reached dir (depth <= 2, so mods/<x>/overlay-manifest.json counts)
        byname = collections.defaultdict(list)
        for d, cat in cands:
            byname[d.name.casefold()].append((d, cat))
        seen = set()
        while new := [(n, d) for n in (self.refs | runs) - seen if n in byname for d, cat in byname[n]
                      if n in (runs if cat == "Run strip" else self.refs)]:
            for n, d in new:
                seen.add(n)
                for f in [*d.glob("*"), *d.glob("*/*"), *d.glob("*/*/*")][:400] if d.is_dir() else []:
                    if f.suffix.casefold() in {".json", ".txt", ".md"}:
                        body = vr.tokens_of(f)
                        self.refs.update(body)
                        runs.update(re.findall(r"(?:unified-za-qa|runs)\s+([a-z0-9][a-z0-9._-]*)", " ".join(body)))
        self.runs, self.closed = runs, len(seen)

    def in_keep_list(self, path):
        p = path.as_posix().casefold()
        return any(k == p or k.startswith(p + "/") or p.startswith(k + "/") for k in self.keep)

    def decide(self, path, category):
        """('delete'|'ask'|'', reason). '' = keep."""
        label = path.name.casefold()
        rel = path.relative_to(ROOT).parts
        if (any(p.casefold() in vr.NEVER or p.startswith(("_", ".")) or vr.protected_name(p) for p in rel)
                or "compass" in label or not vr.ordinary(path) or label == vr.LIVE or self.in_keep_list(path)):
            return "", "guard or vq-prune-keep"
        # root FILE mtimes: deleting a subdir (the 2026-12-03 partial prune) bumps dir mtimes without new work
        files = [c.stat().st_mtime for c in path.iterdir() if c.is_file()] if path.is_dir() else []
        age = time.time() - max(files or [path.stat().st_mtime])
        if category == "Run strip":
            if label in self.runs:
                return "", "run used as an input"
            if age < 86400:
                return "ask", "run touched in the last 24 h"
            return "delete", "QA run no spec/code reads (strip keeps logs, frames, saves, receipts, root records)"
        if label in self.refs:
            return "", "reached by spec, code, record or closure"
        if category == "Temp scratch":
            return ("delete", "temp scratch unchanged 2+ days, no spec/code/record names it") if age > 2 * 86400 else ("", "")
        if category == "Setup delete":
            return "ask", "old setup/checkpoint copy; nothing reaches it, but it is source/launcher material"
        m = vr.REVISION.fullmatch(label)
        if m and path.name in vr.lineage_heads(str(path.parent)):
            return "", "newest sealed revision of its lineage"
        if label in self.prose:
            return "ask", "named only in .pc-work notes (.md)"
        if any(label.startswith(p) for p in self.prefixes):
            return "ask", "matches a label prefix code formats at run time"
        if not m:
            return "ask", "unrevisioned dir (input/pack store like w24/chars2?) nothing names"
        if age < 3 * 86400:
            return "ask", "changed in the last 3 days"
        return "delete", f"superseded revision of {m[1]}*, nothing reaches it"


MODEL = None


def model(cands=None):
    global MODEL
    if MODEL is None:
        MODEL = Model(cands or all_candidates())
    return MODEL


def all_candidates():
    cands = vr.candidates()
    for c in (ROOT / "temp").iterdir():
        if c.is_dir() or c.stat().st_size >= 10_000_000:
            cands.append((c, "Temp scratch"))
    return cands


def vt2_refs(cands=None):  # VR_prune.main's vt_refs signature
    m = model(cands)
    return m, m.runs, 0, len(m.specs), m.missing, m.closed


def vt2_eligible(path, category, refs, runs):  # VR_prune.main's vt_eligible signature; refs is the Model
    decision, why = refs.decide(path, category)
    return why if decision == "delete" or decision == "ask" and ALLOW_ASK else ""


def plan():
    cands = all_candidates()
    m = model(cands)
    assert not m.missing, m.missing[:3]
    rows = {"delete": [], "ask": []}
    for d, cat in cands:
        try:
            if vr.vt_valid(d, cat):
                decision, why = m.decide(d, cat)
                if decision:
                    rows[decision].append((d, cat, why))
        except OSError as e:
            print("excluded", d, e)
    dele = [(d, c) for d, c, _ in rows["delete"]]
    total, alone = vr.joint_freed(dele)
    both, alone2 = vr.joint_freed(dele + [(d, c) for d, c, _ in rows["ask"]])
    checks = f"{len(m.specs)} specs + code constants + records + vq-prune-keep + closure ({m.closed} dirs)"
    for name, kind, sizes, extra in ((PLAN, "delete", alone, total), (ASK, "ask", alone2, both - total)):
        items = sorted(rows[kind], key=lambda r: -sizes.get(r[0].as_posix(), 0))
        with open(name, "w", encoding="utf-8") as out:
            print("# path\tGB freed by this item alone (hardlink-aware)\tcategory\twhy\tchecked references", file=out)
            print(f"# {kind}: {extra / 1e9:.3f} GB physical jointly"
                  + (" on top of vt2-plan.tsv" if kind == "ask" else ""), file=out)
            for d, cat, why in items:
                print(f"{d.as_posix()}\t{sizes.get(d.as_posix(), 0) / 1e9:.6f}\t{cat}\t{why}\t{checks}", file=out)
    by = collections.Counter()
    for d, cat, _ in rows["delete"]:
        by[cat] += alone.get(d.as_posix(), 0)
    print(f"delete {total / 1e9:,.1f} GB in {len(dele)} items; ask-first +{(both - total) / 1e9:,.1f} GB in {len(rows['ask'])}")
    for c, b in by.most_common():
        print(f"  {c}: {b / 1e9:,.1f} GB alone")


def selfcheck():
    segs, into, pre = code_refs([WS / "VH_nemona.py"])
    assert "chars2" in segs and "opening-05" in into, "code model must see W24/'chars2' and QA/'opening-05/save/...'"


if __name__ == "__main__":
    selfcheck()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "plan"
    ALLOW_ASK = "--ask" in sys.argv
    if cmd == "plan":
        plan()
    else:
        vr.vt_refs, vr.vt_eligible = vt2_refs, vt2_eligible
        sys.argv = ["VR_prune.py", "--plan", str(ASK if ALLOW_ASK else PLAN)] + (["--execute"] if cmd == "execute" else [])
        vr.main()
