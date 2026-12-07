"""Preview the VR retention plan. --execute requires the lead's maintenance window.
--plan picks another plan file (VT aggressive plan: temp/vt-prune-plan.txt, VT categories below)."""
import argparse
import functools
import sqlite3
import json
import os
import re
import stat
import sys
import time
import uuid
from pathlib import Path

from MB_common import PRIV, TEMP, PROT_FILE, TOKEN, WS, logger, protected_labels, require_idle, rm_tree

PRIVATE = Path(PRIV)
PLAN = Path(TEMP) / "vr-prune-plan.txt"
RUNS = {"runs", "unified-za-qa"}
LIVE = "rf-open-b1-uj4"
SHARED = Path("C:/Users/sjbel/OneDrive/Documents/ChatGPT/Lumiose Online ZA Recomp/optimization-night")
REVISION = re.compile(r"(.+-)([0-9]+)([a-z]?)$")
STAGES = {".", "w20", "w24", "w12", "w12/mods", "gk", "claude", "claude2"}


def protected_name(name):
    name = name.casefold()
    return (name in {"logs", "log", "frames", "frame", "screenshots", "save", "saves",
                     "keys", "dumps", ".git"} or name.startswith(("save-", "save_", "frames-", "logs-"))
            or "receipt" in name or re.search(r"\.log(?:\.|$)", name) is not None
            or name.endswith((".key", ".keys", ".xci", ".nsp", ".sav")))


def ordinary(path):
    return not path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT


SPEC_TEXTS = []  # queued/held spec bodies from the last references() call (vt_refs reads run inputs from them)
RUN_INPUT = re.compile(r'(?:unified-za-qa|runs)[/\\]+([a-z0-9][a-z0-9._-]*)|"([a-z0-9][a-z0-9._-]*)"')


def references(aggressive=False):
    lists = [Path(TEMP) / "lead-q2.txt", *sorted(Path(TEMP).glob("held-*.txt"))]
    specs = set()
    refs = set()
    for path in [*lists, *([] if aggressive else [Path(PROT_FILE)])]:
        if path == Path(PROT_FILE) and not path.exists():
            continue
        body = path.read_text(encoding="utf-8-sig")
        refs.update(TOKEN.findall(body.casefold()))
        if path in lists:
            for line in body.splitlines():
                line = line.strip().lstrip("\ufeff").strip().strip('"').strip("'")
                if line.casefold().endswith(".json"):
                    spec = Path(line)
                    if not spec.is_absolute():
                        if spec.parts[:2] == ("Paldea", ".pc-work"):
                            spec = Path(*spec.parts[1:])
                        spec = Path(WS).parent / spec
                    specs.add(spec)
    active = Path(TEMP) / "native-test-active.json"
    if active.is_file():
        refs.update(TOKEN.findall(active.read_text(encoding="utf-8-sig").casefold()))
    for runs in RUNS:  # the newest run dir may be live before any record names it
        dirs = [d for d in (PRIVATE / runs).iterdir() if d.is_dir()] if (PRIVATE / runs).is_dir() else []
        refs.update(d.name.casefold() for d in sorted(dirs, key=lambda d: d.stat().st_mtime)[-2:])
    missing = []
    SPEC_TEXTS.clear()
    for spec in specs:
        try:
            SPEC_TEXTS.append(spec.read_text(encoding="utf-8-sig").casefold())
            refs.update(TOKEN.findall(SPEC_TEXTS[-1]))
        except (OSError, UnicodeError):
            missing.append(spec.as_posix())
    return refs, len(lists) - 1, len(specs), sorted(missing)


def eligible(path, category, refs):
    parts = path.relative_to(PRIVATE).parts
    label = path.name.casefold()
    if label.startswith((".", "_")) or label == LIVE or label in refs:
        return ""
    if any(protected_name(part) or not ordinary(PRIVATE.joinpath(*parts[:i]))
           for i, part in enumerate(parts, 1)):
        return ""
    if category == "QA run" and len(parts) == 2 and parts[0] in RUNS:
        receipt = path / "receipt.json"
        if receipt.is_file() and ordinary(receipt):
            try:
                record = json.loads(receipt.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                return ""
            if isinstance(record, dict) and isinstance(record.get("exit_code"), int):
                timestamps = [p.stat().st_mtime for p in (path, receipt, path / "game.log") if p.exists()]
                if time.time() - max(timestamps) >= 2 * 86400:
                    return "exit receipt and at least 2 days old"
    revision = REVISION.fullmatch(label)
    if not revision:
        return ""
    parent = path.parent.relative_to(PRIVATE).as_posix().casefold()
    host = category == "Host build" and parent == "." and revision[1] == "za-mh-"
    stage = category == "Stage revision" and (
        parent in STAGES or (len(parts) == 3 and parts[0].casefold() == "chatgpt"))
    if host or stage:
        if host and label.removeprefix("za-") in refs:
            return ""
        if stage and not stage_marker(path):
            return ""
        successors = []
        for sibling in path.parent.iterdir():
            newer = REVISION.fullmatch(sibling.name.casefold())
            if not newer or newer[1] != revision[1]:
                continue
            rank = (int(newer[2]), newer[3])
            if rank <= (int(revision[2]), revision[3]) or not ordinary(sibling):
                continue
            if host:
                sealed = all((sibling / name).is_file()
                             for name in ("receipt.json", "mh-manifest.json", "lasrecomp.exe"))
            else:
                sealed = stage_marker(sibling)
            if sealed:
                successors.append((rank, sibling.name))
        if successors:
            return "superseded by " + max(successors)[1]
    return ""


def stage_marker(path):
    return path.is_dir() and any(
        child.is_file() and re.search(r"seal|manifest|receipt", child.name, re.I)
        for child in path.iterdir())


ROOT = PRIVATE.parent.parent  # D:/Games/Paldea
INDEX = Path(TEMP) / "vt-index.sqlite"
# VT (2026-12-02, user: delete anything not needed). Being named in .pc-work or qa-protected.txt no longer protects.
VT = {"Run strip", "Stage delete", "Stale head", "Setup delete", "Temp scratch", "Cache", "Duplicate zip"}
CONTAINERS = STAGES - {"."} | {"chatgpt"}
SETUP = [ROOT / "pc-agent-20261114" / n for n in ("scratch", "offline-checkpoint-20261115", "playable", "source")] + [
    ROOT / "paldea-local-setup-d-staging"]
NEVER = {"_ingredients", "_supplied-saves", "sr-cache", "mailbox", "tools", ".git"}
RUN_KEEP = (".json", ".txt", ".log", ".md", ".csv", ".png", ".jpg", ".bmp")  # run root files kept by Run strip


def container(rel):
    """True for a private dir that holds stages rather than being one (w12, chatgpt/IJ, task codes like FO)."""
    parts = rel.split("/")
    return (rel in CONTAINERS or (len(parts) == 2 and parts[0] == "chatgpt")
            or (len(parts) == 1 and re.fullmatch(r"[A-Z][A-Z0-9]{1,3}", parts[0]) is not None))


def candidates():
    """(dir, category) for every run root and stage dir: the units the VT plan decides on."""
    out = []
    for runs in RUNS:
        if (PRIVATE / runs).is_dir():
            out += [(d, "Run strip") for d in (PRIVATE / runs).iterdir() if d.is_dir()]
    todo = [PRIVATE]
    while todo:
        base = todo.pop()
        for d in base.iterdir():
            rel = d.relative_to(PRIVATE).as_posix()
            if not d.is_dir() or not ordinary(d) or d.name in RUNS and base == PRIVATE:
                continue
            (todo.append(d) if container(rel) else out.append((d, "Stage delete")))
    for base in SETUP:
        if base.is_dir():
            out += [(d, "Setup delete") for d in base.iterdir()]
    return out


def tokens_of(path):
    try:
        if path.is_file() and path.stat().st_size < 4_000_000:
            return TOKEN.findall(path.read_text(encoding="utf-8-sig", errors="replace").casefold())
    except OSError:
        pass
    return []


def vt_refs(cands=None):
    """Tokens that keep a dir: queued/held specs (+ live, newest two runs), the release pipeline, MH build manifests,
    launcher .cmd files, then the closure through the root records (json/txt/md) of every dir they name."""
    refs, held, nspecs, missing = references(aggressive=True)
    # QA runs stay only when used as an input: a path into the run or an exact JSON value, not a prose mention.
    runs = {d.name.casefold() for r in RUNS if (PRIVATE / r).is_dir()
            for d in sorted((PRIVATE / r).iterdir(), key=lambda d: d.stat().st_mtime)[-2:]}
    runs |= {LIVE} | {a or b for text in SPEC_TEXTS for a, b in RUN_INPUT.findall(text)}
    active = Path(TEMP) / "native-test-active.json"
    if active.is_file():
        runs.update(TOKEN.findall(active.read_text(encoding="utf-8-sig").casefold()))
    for path in [Path(WS) / "KS_release_layers.md", *Path(WS).glob("MH_mh-*manifest*.json"), *ROOT.glob("*.cmd"),
                 *ROOT.glob("*/*.cmd")]:
        refs.update(tokens_of(path))
    byname = {}
    for d, cat in cands or candidates():
        byname.setdefault(d.name.casefold(), []).append((d, cat))
    seen = set()
    while new := [(n, d) for n in refs | runs if n in byname and n not in seen for d, cat in byname[n]
                  if (n in runs if cat == "Run strip" else n in refs)]:
        for n, d in new:
            seen.add(n)
            if d.is_dir():
                for f in d.iterdir():
                    if f.suffix.casefold() in {".json", ".txt", ".md"}:
                        body = tokens_of(f)
                        refs.update(body)
                        text = " ".join(body)  # shortcut: closure records only add runs by exact token in path form
                        runs.update(m for m in re.findall(r"(?:unified-za-qa|runs)\s*([a-z0-9][a-z0-9._-]*)", text))
    return refs, runs, held, nspecs, missing, len(seen)


@functools.cache
def lineage_heads(parent):
    """Newest sealed revision of each lineage (name minus -NN) in one parent dir."""
    best = {}
    for d in Path(parent).iterdir():
        m = REVISION.fullmatch(d.name.casefold())
        key, rank = (m[1], (int(m[2]), m[3])) if m else (d.name.casefold(), (0, ""))
        if d.is_dir() and stage_marker(d) and rank > best.get(key, ((-1, ""), None))[0]:
            best[key] = (rank, d.name)
    return {name for _, name in best.values()}


def vt_eligible(path, category, refs, runs):
    """Why a VT plan item may go, or "" to keep it. refs keep stages/setup/temp; runs keep QA runs."""
    label = path.name.casefold()
    rel = path.relative_to(ROOT).parts
    if (label in (runs if category == "Run strip" else refs) or label == LIVE or any(p.casefold() in NEVER or p.startswith(("_", ".")) for p in rel)
            or "compass" in label or not ordinary(path)):
        return ""
    if any(protected_name(p) for p in rel):
        return ""
    if category == "Run strip":
        return "QA run not read by any queued/held spec; logs, frames, saves, receipts and root files stay"
    if category == "Stage delete":
        if path.name in lineage_heads(str(path.parent)):
            return ""
        return "not reachable from queued/held specs, release layers or MH manifests; not its lineage's newest sealed revision"
    if category == "Stale head":  # opt-in plan only (vt-prune-plan-heads.txt): overrides the newest-sealed rule
        newest = max([path.stat().st_mtime] + [c.stat().st_mtime for c in path.iterdir()])
        return "lineage head unreferenced and unchanged for 7+ days" if time.time() - newest > 7 * 86400 else ""
    if category == "Setup delete":
        return "old setup/checkpoint copy not reachable from queued/held specs, launchers or release layers"
    if category == "Temp scratch":
        newest = max([path.stat().st_mtime] + ([c.stat().st_mtime for c in path.iterdir()] if path.is_dir() else []))
        return "temp scratch unchanged for 2+ days, no spec reads it" if time.time() - newest > 2 * 86400 else ""
    if category == "Cache":
        return "download/extract cache; recreated on demand"
    if category == "Duplicate zip":
        return "byte-size duplicate of another kept archive"
    return ""


def vt_valid(path, category):
    return (".." not in path.parts and path.is_relative_to(ROOT) and path != ROOT and (
        path.is_relative_to(PRIVATE) and category in {"Run strip", "Stage delete", "Stale head"}
        or category == "Setup delete" and any(path.parent == base for base in SETUP)
        or category == "Temp scratch" and path.parent == ROOT / "temp"
        or category == "Cache" and path == ROOT / "python-cache"
        or category == "Duplicate zip" and path.suffix.casefold() == ".zip" and path.is_file()))


def strip_kept(rel_parts):
    """Run strip keeps any path with a protected component and root files with a record suffix."""
    return any(protected_name(p) for p in rel_parts) or (
        len(rel_parts) == 1 and rel_parts[0].casefold().endswith(RUN_KEEP))


def joint_freed(items):
    """Bytes freed by deleting all items together, from the census index (every link of a file must go).
    Returns (total, {item: bytes freed by it alone})."""
    plan = {p.as_posix(): cat for p, cat in items}
    db = sqlite3.connect(f"file:{INDEX.as_posix()}?mode=ro", uri=True)
    total, alone, cur, links = 0, dict.fromkeys(plan, 0), None, []

    def settle():
        nonlocal total
        owners = set()
        for path, size in links:
            parts = path.split("/")
            hit = None
            for i in range(len(parts), 2, -1):  # a file item (zip) is its own head
                head = "/".join(parts[:i])
                if head in plan:
                    hit = head
                    break
            if hit is None:
                return
            inner = parts[len(hit.split("/")):]
            if plan[hit] == "Run strip" and strip_kept(inner) or plan[hit] != "Run strip" and any(map(protected_name, inner)):
                return
            owners.add(hit)
        total += links[0][1]
        if len(owners) == 1:
            alone[owners.pop()] += links[0][1]

    for ino, size, path in db.execute("select ino, size, path from f order by ino"):
        if ino != cur:
            if links:
                settle()
            cur, links = ino, []
        links.append((path, size))
    if links:
        settle()
    return total, alone


def prune(path, execute, log, run_root=False, files=None):
    if protected_name(path.name):
        return 0
    info = path.lstat()
    if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return 0
    if stat.S_ISDIR(info.st_mode):
        size = 0
        for child in path.iterdir():
            if run_root == "strip" and strip_kept([child.name]):
                continue
            if not run_root or run_root == "strip" or (child.name in {"data", "data-home"} and child.is_dir()):
                size += prune(child, execute, log, files=files)
        if not run_root and execute and not any(path.iterdir()):
            log(f"REMOVE {path}")
            path.rmdir()
        return size
    # Hardlinked files are removed too: other links keep their data; the plan only counts bytes whose every link is deleted.
    if files is not None:
        files.append(info)
    if execute:
        log(f"REMOVE {path}")
        return rm_tree(path, True, log)
    return info.st_size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--plan", type=Path, default=PLAN)
    args = parser.parse_args()
    execute = args.execute
    assert strip_kept(["receipt.json"]) and strip_kept(["frames", "a.png"]) and not strip_kept(["data", "x.json"])
    assert protected_name("build.log") and protected_name("frames") and not protected_name("mods")
    require_idle(execute)
    refs, _, _, missing = references()
    if execute and missing:
        raise SystemExit(f"REFUSED: {len(missing)} queued or held specs cannot be checked")
    log = logger("vr-prune.log")
    entries = []
    for line in args.plan.read_text(encoding="utf-8-sig").splitlines():
        if not line or line.startswith("#"):
            continue
        raw, gb, category, _, _ = line.split("\t")
        path = Path(raw)
        if category in VT and not vt_valid(path, category) or category not in VT and (
                ".." in path.parts or not path.is_relative_to(PRIVATE)):
            raise SystemExit(f"Invalid path in plan: {raw}")
        entries.append((path, gb, category))
    vt = any(category in VT for _, _, category in entries)
    if vt:
        refs, runs, _, _, missing, _ = vt_refs()
        if execute and missing:
            raise SystemExit(f"REFUSED: {len(missing)} queued or held specs cannot be checked")
    else:
        stage_and_run_labels = [path.name for path, _, category in entries if category != "Host build"]
        refs.update(name.casefold() for name in protected_labels(stage_and_run_labels))
    check = lambda path, category: vt_eligible(path, category, refs, runs) if category in VT else eligible(path, category, refs)
    items = []
    for path, gb, category in entries:
        if path.exists() and (path.is_dir() or category in VT) and check(path, category):
            items.append((path, gb, category))
        else:
            log(f"SKIP {path} (no longer eligible)")
    if not execute:
        for path, gb, category in items:
            log(f"DRY RUN {gb} GB {category}: {path}")
        log(f"DRY RUN total {sum(float(gb) for _, gb, _ in items):,.3f} GB reclaimable in {len(items)} of {len(entries)} plan items")
        if vt and INDEX.is_file():
            total, _ = joint_freed([(path, category) for path, _, category in items])
            log(f"DRY RUN joint physical total {total / 1e9:,.3f} GB (census index {time.ctime(INDEX.stat().st_mtime)})")
        return
    if any(not ordinary(parent) for parent in (PRIVATE, *PRIVATE.parents)):
        raise SystemExit("REFUSED: private staging is a reparse point")
    sys.path.insert(0, str(PRIVATE.parent / "mailbox"))
    from pc_slot_runner import host_state, slot_state

    if slot_state()["occupied"]:
        raise SystemExit("REFUSED: shared test slot is occupied")
    lock = SHARED / "active-test.lock"
    token = uuid.uuid4().hex
    try:
        with lock.open("x", encoding="utf-8") as stream:
            json.dump({"token": token, "test": "vr-prune", "harness_pid": os.getpid()}, stream)
    except FileExistsError:
        raise SystemExit("REFUSED: shared test slot is occupied") from None
    try:
        require_idle(True)
        host = host_state()
        if not host["host_inventory_visible"] or host["competing_work"]:
            raise SystemExit("REFUSED: active work or unavailable process inventory")
        if vt:
            refs, runs, _, _, missing, _ = vt_refs()
        else:
            refs, _, _, missing = references()
            refs.update(name.casefold() for name in protected_labels(stage_and_run_labels))
        if missing:
            raise SystemExit("REFUSED: queued or held specs changed")
        for path, _, category in items:
            if path.exists() and check(path, category):
                prune(Path(chr(92) * 2 + '?' + chr(92) + os.path.abspath(path)), True, log, run_root="strip" if category == "Run strip" else category == "QA run")
    finally:
        if json.loads(lock.read_text(encoding="utf-8")).get("token") == token:
            lock.unlink()


if __name__ == "__main__":
    main()
