"""Prepare a W12 runtime layer before the W17 mount edits its personal table."""
import argparse
from functools import partial
import hashlib
import json
import re
import os
from pathlib import Path
import posixpath
import shutil
import subprocess
import sys
import tempfile

from W21_inventory import (ASSUMED_ROOT, GAME_LIMIT, check_path_lengths, digest, fit, long_name, members,
                           publish, verify)
import W21_launch
import W21_layers
import W21_tables


PERSONAL = Path("romfs/avalon/data/personal_array.bin")
W12 = Path("mods/w12-sv-pokemon")
W12_STAGE = "w12-forms-03b"
W12P_MOD = Path("mods/w12p-trainer-packs")   # W12Q: SV-only species as stock-shaped packs (trainer parties)
PACKAGED_MODS = (
    "w4-world", "w4d-dlc1", "w4d-dlc2", "w16-behavior",
    "w7-flags", "w6t-trainers", "w6c-trainers", "w9-bosses",
    "w9-bousou", "cl-raids", "ds-bosses", "dy-mesagoza",
    "w4z-area-zero", "ce-doors", "w5-ao", "w5r-registration",
    "dn-terarium", "eb-rooms", "eh-academy", "w6-opening",
    "w20-moves", "w20h-weather", "w19-items", "ch-services", "cv-raids",
    "w4d2-parity",
    "w4town-towns", "w13-gifts", "w5d-dlc-spawns", "w5-wrlv",
    "w6t-wrlv", "w6c-wrlv", "ce-wrlv", "dy-wrlv", "eh-wrlv", "ch-wrlv", "cl-wrlv", "cv-wrlv",
)

PACKAGED_PREFIX = {"w6-opening": "overlay"}

# HB (2026-12-01, GY_seamless.md item 8): the release ships ONE outdoor Paldea area, the composed p1_wrlv world
# (w4town-towns overlay: base p1_wrld + lod,water,clod,detail,wmat,w4t,w4c,town,grass with the st02 options), lit with
# BC5 (w11-sky-bc5). The bare p1_wrld overlay is a build input only. W21_LEGACY_WORLD=1 rolls back to the previous
# path (p1_wrld overlay packaged too, BC3 light bound to p1_wrld).
RELEASE_AREA = "p1_wrlv"
WORLD_STAGE, LEGACY_WORLD_STAGE = "w4town-towns", "w4-world"
LIGHT_STAGES = {False: ("w11-sky-bc5", "env_bc_wrld5"), True: ("w11-lighting", "env_bc_wrld3")}
LEGACY_AREA = re.compile(rb"p1_(?:rg\d\d|reg\d|0501|poco|t\d\d_\d\d|tc\d\d|tt\d\d|vg[a-z]\d|mesa|wrld)\x00")
BORDER_WATCHER = (b"LARECOMP_QA_W4_CROSS", b"LARECOMP_QA_W4_BORDERS", b"W4_region_cross")
# HX: many stages ship their own whole field_scene_area_array.bin (125 stock rows + theirs). A release mount holds
# exactly one, at the world manifest's path: the union of every packaged registry, minus the split test areas.
REGISTRY_NAME = "field_scene_area_array.bin"


def stage_ancestors():
    from W21_install import load_steps
    _, steps = load_steps()
    done = {}

    def walk(key):
        if key not in done:
            done[key] = set()
            for parent in steps[key].get("depends", ()):
                done[key] |= {parent} | walk(parent)
        return done[key]

    for key in steps:
        walk(key)
    return done


def union_rows(sources, ancestors, stock):
    """sources: [(stage, rows)]. A row that a dependent stage changed is stale; two live versions are a conflict."""
    held = {}
    for stage, rows in sources:
        for row in rows:
            name = row["areaInfo"]["areaName"]
            if name in stock:
                if row != stock[name]:
                    raise ValueError(f"{stage} changes the stock registry row {name}")
            elif not LEGACY_AREA.fullmatch(name.encode() + b"\0"):
                held.setdefault(name, []).append((stage, row))
    result = []
    for name, versions in held.items():
        stale = [row for stage, row in versions
                 if any(stage in ancestors.get(later, ()) and other != row for later, other in versions)]
        live = []
        for _, row in versions:
            if row not in stale and row not in live:
                live.append(row)
        if len(live) != 1:
            raise ValueError(f"Conflicting registry rows for {name}: {sorted({s for s, _ in versions})}")
        result.append(live[0])
    return result


def combine_registry(sources, world_body, ancestors=None):
    """sources: [(stage, registry bytes)]. The lit world body supplies the release area row."""
    from za_academy_area_registry import original_registry
    from W9_flat import Schema
    from W9_flat_write import encode

    data, reflection = original_registry()
    schema = Schema(reflection)

    def decode(body):
        return schema.decode(body, enum_names=False)["values"]

    stock = decode(data)
    by_name = {row["areaInfo"]["areaName"]: row for row in stock}
    world, = [r for r in decode(world_body) if r["areaInfo"]["areaName"] == RELEASE_AREA]
    extra = union_rows([(stage, decode(body)) for stage, body in sources if stage != WORLD_STAGE],
                       stage_ancestors() if ancestors is None else ancestors, by_name)
    rows = stock + [world] + [r for r in extra if r["areaInfo"]["areaName"] != RELEASE_AREA]
    body = encode(schema, {"values": rows})
    if decode(body) != rows:
        raise ValueError("Combined registry failed readback")
    return body


def legacy_world():
    return os.environ.get("W21_LEGACY_WORLD") == "1"


# HX: w5-wrlv (HX_w5_wrlv.py) is these three layers renamed to p1_wrlv with one table set; a release mounts only it.
# IT: <step>-wrlv (IT_wrlv.py) is each other p1_wrld content layer on p1_wrlv; a release mounts it, not the original.
WRLV_SUPERSEDES = {
    "w6t-wrlv": "w6t-trainers", "w6c-wrlv": "w6c-trainers", "ce-wrlv": "ce-doors", "dy-wrlv": "dy-mesagoza",
    "eh-wrlv": "eh-academy", "ch-wrlv": "ch-services", "cl-wrlv": "cl-raids", "cv-wrlv": "cv-raids",
}
LEGACY_ONLY_MODS = (LEGACY_WORLD_STAGE, "w5-ao", "w5r-registration", "w13-gifts", *WRLV_SUPERSEDES.values())
RELEASE_ONLY_MODS = ("w5-wrlv", *WRLV_SUPERSEDES)
# Release spawn rule: exactly one copy of each of the five spawn tables, under mods/w5-wrlv. Every other stage's whole
# copy is an input to that merge and is never mounted itself; a row that a dependent stage rewrote replaces the older
# one. SPAWN_DROPPED stages are not even inputs (w9-bousou's tables are a QA swap that edits stock Lumiose rows).
SPAWN_DROPPED = ("w9-bousou",)
SPAWN_HOME = "mods/w5-wrlv/romfs"
WORLD_ROOT = f"romfs/world/ik_scene/field/area/{RELEASE_AREA}_/{RELEASE_AREA}"


def spawn_tables():
    from W5R_build import TABLE_PATHS
    from HX_w5_wrlv import KEY_FIELD
    return {TABLE_PATHS[key] + ".bin": key for key in KEY_FIELD}


def merge_spawns(layer, inputs, ancestors):
    """inputs: {logical path: [(stage, source file)]}. Writes the one release copy of each table."""
    from HX_w5_wrlv import merge_table
    tables = spawn_tables()
    if inputs and inputs.keys() != tables.keys():
        raise ValueError("Release spawn tables are incomplete")
    for logical, sources in inputs.items():
        bodies = [path.read_bytes().replace(b"p1_wrld", b"p1_wrlv") for _, path in sources]
        newer = {i: {j for j, (later, _) in enumerate(sources) if stage in ancestors.get(later, ())}
                 for i, (stage, _) in enumerate(sources)}
        body, _ = merge_table(tables[logical], bodies, newer)
        dest = fit(layer / SPAWN_HOME / logical)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)


# IU: the NPC placement/spawner tables and the W7 system flags (W21_tables.py) get the same treatment: every release
# stage's copy is a merge input and the one merged copy is mounted under SPAWN_HOME.
def table_lineage(ancestors=None):
    """newer(a, b) from the step graph; a <step>-wrlv stage counts as the layer it was renamed from."""
    ancestors = stage_ancestors() if ancestors is None else ancestors

    def origin(stage):
        return WRLV_SUPERSEDES.get(stage, stage.removesuffix("-sv"))

    def newer(later, earlier):
        later_origin, earlier = origin(later), origin(earlier)
        built_on = ancestors.get(later, set()) | ancestors.get(later_origin, set())
        return later_origin != earlier and earlier in {origin(stage) for stage in built_on}

    return newer


def add_table(tables, logical, stage, source, mod):
    tables.setdefault(logical, []).append((stage, source, mod))


def table_base(tables, logical, expected):
    """The collected copy an overlay was built on (its bytes before or after the area rename), or None."""
    for stage, source, mod in tables.get(logical, ()):
        if was_named(source, expected) is not None:
            return stage, source, mod
    return None


def write_tables(layer, tables, report, merge=None):
    merge = merge or W21_tables.merge_tables
    inputs = {logical: [(stage, source) for stage, source, _ in rows] for logical, rows in tables.items()}
    for logical, body in merge(inputs, table_lineage(), report).items():
        dest = fit(layer / SPAWN_HOME / logical)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.unlink(missing_ok=True)   # never write through a hard link into a sealed stage
        dest.write_bytes(body)


def check_single_holders(packaged, logicals, kind):
    mods = list((packaged / "mods").iterdir()) if (packaged / "mods").is_dir() else []
    for logical in logicals:
        holders = [mod.name for mod in mods if os.path.isfile(long_name(mod / "romfs" / logical))]
        if len(holders) > 1:
            raise ValueError(f"Competing {kind} tables in the release mount: {logical}: {holders}")


def link_world_root(layer, links):
    """Append the retargeted layers' SubScene links to the one p1_wrlv root (both aliases)."""
    import W4_scene_write as scenes
    mods = list((layer / "mods").iterdir())
    for link in links:
        logical = posixpath.normpath(f"{posixpath.dirname(WORLD_ROOT)}/{link}")
        if not any(os.path.isfile(long_name(mod / logical)) for mod in mods):
            raise ValueError(f"World root link without a mounted target: {link}")
    for suffix in ("", "_0"):
        target, = [mod / f"{WORLD_ROOT}{suffix}.trscn" for mod in mods
                   if (mod / f"{WORLD_ROOT}{suffix}.trscn").is_file()]
        scene = scenes.parse(target.read_bytes())
        for link in links:
            if link not in scene["deps"]:
                scene["objects"].append(scenes.subscene(link))
                scene["deps"].append(link)
        body = scenes.write(scene)
        if scenes.parse(body) != scene:
            raise ValueError("Patched world root failed readback")
        target.unlink()   # may be a hard link to the sealed stage
        target.write_bytes(body)


def was_named(path, expected):
    """None: not that file. False: those bytes. True: those bytes before the p1_wrld -> p1_wrlv rename."""
    if digest(path) == expected:
        return False
    old = path.read_bytes().replace(b"p1_wrlv", b"p1_wrld")
    return True if hashlib.sha256(old).hexdigest() == expected else None


def overlay_renamed(source, dest, expected):
    """overlay_member for a member sealed against p1_wrld that lands on a renamed release base."""
    overlay_member(source, dest, expected)
    body = dest.read_bytes()
    if b"p1_wrld" in body:
        dest.unlink()
        dest.write_bytes(body.replace(b"p1_wrld", b"p1_wrlv"))


def packaged_mods(legacy=None):
    legacy = legacy_world() if legacy is None else legacy
    left_out = RELEASE_ONLY_MODS if legacy else LEGACY_ONLY_MODS
    return tuple(s for s in PACKAGED_MODS if s not in left_out)


def world_root(stages, legacy):
    if legacy:
        root, = stages[LEGACY_WORLD_STAGE]
        return root
    root, = [r for r in stages[WORLD_STAGE] if r.name == "overlay"]
    return root


def check_release_world(packaged, manifest, registry_body):
    """No split test area rows, no border watcher and one spawn table set in a release mount."""
    if manifest["area_id"] != RELEASE_AREA:
        raise ValueError(f"Release world is {manifest['area_id']}, expected {RELEASE_AREA}")
    legacy = sorted({m.group(0)[:-1].decode() for m in LEGACY_AREA.finditer(registry_body)})
    if legacy:
        raise ValueError(f"Release registry holds legacy split areas: {legacy}")
    mods = list((packaged / "mods").iterdir()) if (packaged / "mods").is_dir() else []
    if mods:
        check_single_holders(packaged, spawn_tables(), "spawn")
    for mod in mods:
        for rel, path in members(mod / "exefs") if (mod / "exefs").is_dir() else ():
            if "region_cross" in rel.as_posix() or any(m in path.read_bytes() for m in BORDER_WATCHER):
                raise ValueError(f"Region border watcher in the release mount: {mod.name}/exefs/{rel}")


# These stages validate inputs or produce source data consumed by later stages.
NO_RUNTIME_OUTPUT = (
    "uv-area-zero-qa",
    "ay-validate", "w13-compass-apply", "w4-dlc-sources", "w4-scene-points",
    "w4c-ground", "w16-extract", "w12-materialize", "w18-custom",
    "w12-spawn-conditions",
    "w18-vj-881",   # VJ: 881 mesh/texture revision, overlaid onto the W12 layer by add_w18_vj (not its own mod)
    "w4l-seams", "w5sv-tables", "w12-pokemon", "w12-ogerpon-textures", "w12-forms-03",
    "ar-icons", "w22-passives", "w13-consumers", "tm-bp-policy",
    "tt-bbq",   # TT: host table read by the tt-bbq module (LARECOMP_TT_BBQ_TABLE); no romfs; launch wiring after the MH label
    "w12p-trainer-packs",   # staging/QA revision; the runtime packs its own composed W12 layer (build_trainer_packs)
    "w11-spawn-filters",
    "w4v-layers", "w4t-terrain", "w9t-tera", "um-rooms",
)


def packaged_roots(stage, roots, profile):
    for root in roots:
        if stage == "dy-wrlv" and root.name == "services-03":
            continue  # QY is composed with the effective scenes and event tables below.
        if stage == "w4town-towns" and root.name != "overlay":
            continue  # The town layer is already baked into the companion world overlay.
        if stage == "w13-gifts":
            yield root / ("stock-world" if profile == "stock" else "compass-world")
        elif stage == "w5d-dlc-spawns":
            yield root / "w5dk1w"
            yield root / "w5db2w"
        else:
            yield root / PACKAGED_PREFIX.get(stage, "")


def map_packaged_mods(layer, outputs, profile, legacy=None, tables=None):
    """Receive edition/profile-selected stage roots from W21 outputs().

    A release mount leaves out every stage registry and returns them as [(stage, bytes)] for combine_registry.
    With a tables dict (release), NPC and flag table copies are collected there instead of mounted.
    """
    legacy = legacy_world() if legacy is None else legacy
    layer.mkdir()
    registries = []
    spawn_paths = {} if legacy else spawn_tables()
    spawn_inputs, owners = {}, {}
    ancestors = {} if legacy else stage_ancestors()
    for stage in packaged_mods(legacy):
        for root in packaged_roots(stage, outputs.get(stage, ()), profile):
            found = False
            for rel, source in members(root / "mods"):
                parts = rel.parts
                if not ((len(parts) >= 3 and parts[1] in ("romfs", "exefs"))
                        or (len(parts) == 2 and parts[1] == "mod.json")):
                    continue
                if not legacy and source.name == REGISTRY_NAME:
                    registries.append((stage, source.read_bytes()))
                    found = True
                    continue
                logical = Path(*parts[2:]).as_posix()
                if parts[1] == "romfs" and logical in spawn_paths:
                    if stage not in SPAWN_DROPPED:
                        spawn_inputs.setdefault(logical, []).append((stage, source))
                    found = True
                    continue
                if tables is not None and parts[1] == "romfs" and logical in W21_tables.TABLES:
                    add_table(tables, logical, stage, source, parts[0])
                    found = True
                    continue
                dest = fit(layer / "mods" / rel)
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.exists() and digest(source) != digest(dest):
                    owner = owners.get(rel)
                    if stage in ancestors.get(owner, ()):
                        found = True   # a dependent stage already replaced this file
                        continue
                    if owner not in ancestors.get(stage, ()):
                        raise ValueError(f"Incompatible packaged files at {rel}")
                    dest.unlink()
                if not dest.exists():
                    os.link(source, dest)
                    owners[rel] = stage
                found = True
            if not found:
                raise ValueError(f"{stage} has no packaged mod files")
    merge_spawns(layer, spawn_inputs, ancestors)
    for stage in packaged_mods(legacy):
        for root in packaged_roots(stage, outputs.get(stage, ()), profile):
            if not (root / "w4-area-patch").exists():
                continue
            manifest = json.loads((root / "overlay-manifest.json").read_bytes())
            for row in manifest["w4_area_patch"]:
                matches = [child(mod / "romfs", row["logical_path"]) for mod in (layer / "mods").iterdir()]
                dest, = [p for p in matches if p.is_file() and digest(p) == row["replaces_sha256"]]
                overlay_member(child(root, row["relative_file"]), dest, row["sha256"])
    links = []
    for stage in () if legacy else WRLV_SUPERSEDES:
        for root in packaged_roots(stage, outputs.get(stage, ()), profile):
            if (root / "overlay-manifest.json").is_file():
                links += json.loads((root / "overlay-manifest.json").read_bytes()).get("root_links", [])
    if links:
        link_world_root(layer, list(dict.fromkeys(links)))
    return registries


def materialize_w12(data, source, apply_w17):
    """data is a fresh scratch tree owned by the caller on the staging volume."""
    data.mkdir(exist_ok=False)
    target = data / W12
    for rel, path in members(source):
        if rel != Path("mod.json") and rel.parts[0] != "romfs":
            continue
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if rel == PERSONAL:
            shutil.copyfile(path, dest)
        else:
            os.link(path, dest)
    if not (target / PERSONAL).is_file():
        raise ValueError("W12 stage is missing the personal table")
    apply_w17(data)


def materialize_dex_layer(data, source, edition):
    if edition not in ("scarlet", "violet"):
        raise ValueError("Expected a Scarlet or Violet donor")

    def apply_w17(scratch):
        # W17 resolves its edition-specific overlay and plan at import time.
        subprocess.run(
            [sys.executable, "-B", "-c",
             "import sys, W17_mount; W17_mount.mount(sys.argv[1])", str(scratch.resolve())],
            cwd=Path(__file__).resolve().parent,
            env={**os.environ, "W17_EDITION": edition},
            check=True,
        )

    materialize_w12(data, source, apply_w17)


def build_trainer_packs(layer, packaged):
    """W12Q: after the W12 runtime layer is final (03-b + W17 dex + FP textures + cries), pack every W12 form folder
    into layer/mods/w12p-trainer-packs (W12P_pack.write_revision: w12p/data.trpfd, data.trpfs.tail, members.bin,
    w12p.json) so the W12P host merge registers them like stock packs. Packs are made from the exact loose bytes the
    runtime mounts; the W12P check (0 problems) and the override rule against the packaged mods gate publication."""
    import W12P_pack as P
    source = layer / W12
    if not P.source_folders(source, "all"):
        return None   # fixtures and trees without species folders
    dest = layer / W12P_MOD
    out = P.write_revision(source, dest, dest.name, source="w21-runtime", folders="all")
    stats = {}
    bad = P.check(root=dest, stats=stats)
    record = json.loads((dest / P.PAYLOAD / "w12p.json").read_bytes())
    if (packaged / "mods").is_dir():
        bad += P.qa_overrides(r=record, data=packaged)
    if bad:
        raise ValueError(f"W12P trainer packs failed: {bad[:3]}")
    return {**out, "check": stats}


def child(root, relative):
    path = root / relative
    plain = long_name(path)
    if (not relative or Path(relative).anchor or ".." in Path(relative).parts
            or Path(os.path.realpath(plain)) != Path(plain) or path == root):
        raise ValueError(f"Invalid stage member: {relative}")
    return fit(path)


def overlay_member(source, dest, expected):
    if digest(source) != expected:
        raise ValueError(f"Changed stage member: {source.name}")
    dest = fit(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.unlink(missing_ok=True)
    os.link(source, dest)


def map_rooms(packaged, root, registries=None, tables=None):
    """With a registries list (release), the room registry joins the union instead of replacing a mounted one.
    With a tables dict, room NPC and flag tables join the table merge."""
    merged = () if tables is None else W21_tables.TABLES
    chunk_tables = {}
    manifest = json.loads((root / "manifest.json").read_bytes())
    station = packaged / "mods/violet-station-assets/romfs"
    for name, expected in manifest["chunks"].items():
        folder = child(root.parent, name)
        receipt = folder / "manifest.json"
        if digest(receipt) != expected:
            raise ValueError("Changed EA room chunk")
        for rel, row in json.loads(receipt.read_bytes())["files"].items():
            if rel in merged:
                if rel not in manifest["before"]:
                    source = child(folder / "romfs", rel)
                    if digest(source) != row["sha256"]:
                        raise ValueError(f"Changed stage member: {source.name}")
                    chunk_tables[rel] = source
                continue
            if rel not in manifest["before"] and not (registries is not None and Path(rel).name == REGISTRY_NAME):
                place = overlay_member if registries is None else overlay_renamed
                place(child(folder / "romfs", rel), child(station, rel), row["sha256"])
    for rel, old in manifest["before"].items():
        registry = manifest["registry"]
        if registries is not None and Path(rel).name == REGISTRY_NAME:
            source = child(root / "romfs", rel)
            if digest(source) != manifest["files"][rel]["sha256"]:
                raise ValueError("Changed EA room registry")
            registries.append(("ea-rooms", source.read_bytes()))
            continue
        if rel in merged:
            source = child(root / "romfs", rel)
            if digest(source) != manifest["files"][rel]["sha256"]:
                raise ValueError(f"Changed stage member: {source.name}")
            if table_base(tables, rel, old) is None:
                raise ValueError("EA room base differs from staged prerequisite")
            chunk_tables[rel] = source
            continue
        dest = child(packaged, registry) if registry.endswith("/romfs/" + rel) else child(station, rel)
        renamed = was_named(dest, old)
        if renamed is None or (renamed and registries is None):
            raise ValueError("EA room base differs from staged prerequisite")
        place = overlay_member if registries is None else overlay_renamed
        place(child(root / "romfs", rel), dest, manifest["files"][rel]["sha256"])
    for rel, source in chunk_tables.items():
        add_table(tables, rel, "ea-rooms", source, "violet-station-assets")


def map_cast(packaged, root, tables=None, gym=()):
    manifest = json.loads((root / "sv-manifest.json").read_bytes())
    # The W6 cast rows are copies of the W25 rows and replace them, so they must come from these W25 tables.
    for rel, expected in manifest.get("w6_base_sha256", {}).items():
        if all(json.loads((r / "manifest.json").read_bytes())["files"].get(rel, {}).get("sha256") != expected
               for r in gym):
            raise ValueError("W24 W6 cast base digest mismatch")
    placement, = [rel for rel in manifest["files"] if rel.endswith("/placement_npc_spawner_data_array.bin")]
    base = manifest["base_tables_sha256"]["placement"]
    asset_hash = manifest["base_tables_sha256"].get("asset")
    merged = () if tables is None else W21_tables.TABLES
    if placement in merged:
        held = table_base(tables, placement, base)
        if held is None:
            raise ValueError("W24 placement table base digest mismatch")
        target = packaged / "mods" / held[2] / "romfs"
        renamed = was_named(held[1], base)
        for rel in manifest["files"]:
            if (rel in merged and rel.endswith("/npc_asset_data.bin") and asset_hash
                    and table_base(tables, rel, asset_hash) is None):
                raise ValueError("W24 asset table base digest mismatch")
    else:
        candidates = [(mod / "romfs", was_named(mod / "romfs" / placement, base))
                      for mod in (packaged / "mods").iterdir() if (mod / "romfs" / placement).is_file()]
        (target, renamed), = [c for c in candidates if c[1] is not None]
    for rel in manifest["files"]:
        if not rel.endswith("/npc_asset_data.bin") or rel in merged:
            continue
        current = child(target, rel)
        if asset_hash and (not current.exists() or was_named(current, asset_hash) is None):
            raise ValueError("W24 asset table base digest mismatch")
        if not asset_hash and any(child(mod / "romfs", rel).exists() for mod in (packaged / "mods").iterdir()):
            raise ValueError("W24 requires the stock asset table")
    for rel, row in manifest["files"].items():
        if rel in merged:
            source = child(root / "romfs", rel)
            if digest(source) != row["sha256"]:
                raise ValueError(f"Changed stage member: {source.name}")
            add_table(tables, rel, "w24-npcs-sv", source, target.parent.name)
            continue
        place = overlay_renamed if renamed else overlay_member
        place(child(root / "romfs", rel), child(target, rel), row["sha256"])


def mount_w24(packaged, stages, legacy, tables):
    if stages.get("w24-npcs"):
        overlay, cast = stages["w24-npcs"]
        # The v1 overlay is QA only. The release's redirects are part of the SV cast.
        for rel, source in members(overlay / "mods") if legacy else ():
            if len(rel.parts) >= 3 and rel.parts[1] in ("romfs", "exefs"):
                overlay_member(source, packaged / "mods" / rel, digest(source))
        map_cast(packaged, cast, tables, stages.get("w25-gym-tests", ()))


def assemble_cries(root):
    import CJ_cries
    if CJ_cries.inputs()[-1] != root:
        raise ValueError("CJ source selection differs from the install")
    banks, _ = CJ_cries.assemble()
    return banks


def light_registry(body, area):
    from BC3_assets import registry_with_light
    return registry_with_light(body, area)


def light_registry_bc5(body, area):
    from BC5_sky import registry_with_light
    return registry_with_light(body, area)


def check_references(roots):
    from FO_refcheck import check, default_stock, layers_from_roots
    if not roots or not all(root.is_dir() for root in roots):
        raise ValueError(f"Missing reference check roots: {roots}")
    files, _ = layers_from_roots(roots)
    result = check(files, default_stock())
    failures = [row for row in result["rows"]
                if row["referrer"].endswith((".trmtr", ".trmdl", ".trmmt", ".trmsh"))]
    if failures or result["unreadable"]:
        raise ValueError(f"Mounted reference check failed: {failures[:3]}, {result['unreadable'][:3]}")


def add_w12_textures(layer, stages):
    qb, = [root for root in stages["w12-pokemon"]
           if root.name == "w12-sv-pokemon-qb-textures-01"]
    ogerpon, = stages["w12-ogerpon-textures"]
    mod = layer / W12
    textures = {}
    for root in (qb, ogerpon):
        manifest = json.loads((root / "overlay-manifest.json").read_bytes())
        for row in manifest["files"]:
            relative = row["relative_file"]
            if relative.startswith("romfs/"):
                textures[relative] = (root, row["sha256"])
    # The sealed forms revision takes precedence over both repair layers.
    for relative, (root, expected) in textures.items():
        dest = child(mod, relative)
        if not dest.exists():
            overlay_member(child(root, relative), dest, expected)


def add_w18_vj(layer, stages):
    """VJ: replace 881 Rushing Currents' LOD0 buffer/LOD table/body textures in the W12 layer with the sealed
    w18-vj-881-01 revision (new UVs + rebuilt textures; positions, skin, skeleton and motions are the user's).
    The stage is tied to one 881 build: a layer whose 881 buffer differs is refused, a layer without 881 skips."""
    for root in stages.get("w18-vj-881", ()):
        manifest = json.loads((root / "overlay-manifest.json").read_bytes())
        mod = layer / W12
        pins = manifest.get("source_pins", {})
        rel_dir = "romfs/ik_pokemon/data/pm0881/pm0881_00_00/"
        if not (mod / rel_dir / "pm0881_00_00.trmbf").is_file():
            continue
        for name, pin in pins.items():
            if digest(mod / rel_dir / name)[:len(pin)] != pin:
                raise ValueError(f"W12 layer carries a different 881 build than w18-vj-881 expects: {name}")
        for row in manifest["files"]:
            relative = row["relative_file"]
            if relative.startswith(rel_dir):
                overlay_member(child(root, relative), child(mod, relative), row["sha256"])


def publish_runtime(base, install, stages, edition, profile, host, executable, host_sha,
                    apply_w17=None, cries=assemble_cries, lighting=None,
                    trainer_packs=build_trainer_packs, legacy=None, combine=combine_registry,
                    table_report=None, merge=None, launch=None, final_text=None, sv_shop_source=None,
                    weather_source=None, spawn_masks=None, animation_stock=None, animation_fetch=None,
                    animation_cast=None, memory=None):
    import W21_animation

    legacy = legacy_world() if legacy is None else legacy
    if weather_source is not None and legacy:
        raise ValueError("SV weather requires the W21 release world")
    if spawn_masks is not None and legacy:
        raise ValueError("SV spawn phases require the W21 release world")
    doors = stages.get('uf-doors', ())
    if doors:
        from ST_open_preflight import check_uf

        if legacy:
            raise ValueError('UF doors require the W21 release world')
        door_stage, door_materials = doors
        door_report = check_uf(door_stage)
    league_stage = None
    if not legacy and stages.get("uu-league"):
        import VC_league
        from ST_open_preflight import check_vc

        league_stage, = stages["uu-league"]
        check_vc(league_stage)
    lighting = lighting or (light_registry if legacy else light_registry_bc5)
    packaged = base / "packaged"
    layer = base / "layer"
    source, = stages[W12_STAGE]
    if apply_w17 is None:
        materialize_dex_layer(layer, source, edition)
    else:
        materialize_w12(layer, source, apply_w17)
    add_w12_textures(layer, stages)
    add_w18_vj(layer, stages)
    if apply_w17 is None:
        from FP_w12 import REVISION, missing_textures
        romfs = layer / W12 / "romfs"
        for rel in missing_textures(romfs).values():
            dest = romfs / rel
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.link(REVISION / rel, dest)
    tables = None if legacy else {}
    registries = map_packaged_mods(packaged, stages, profile, legacy, tables)
    for city_materials in stages.get('um-city-materials', ()):
        from UM_city import mount

        mount(packaged, city_materials)
    if spawn_masks is not None:
        from SM_spawn_phase import project

        logical = next(path for path, key in spawn_tables().items() if key == "spawner")
        spawner = fit(packaged / SPAWN_HOME / logical)
        spawner.write_bytes(project(spawner.read_bytes(), spawn_masks))
    for root in stages.get("ea-rooms", ()):
        map_rooms(packaged, root, None if legacy else registries, tables)
    mount_w24(packaged, stages, legacy, tables)
    centers = stages.get("ts-centers", ()) if not legacy else ()
    services = [root for root in stages.get("dy-wrlv", ())
                if not legacy and (stages.get("if-picker-ij") or centers) and root.name == "services-03"
                and (root / "manifest.json").is_file()]
    if services:
        import QY_seamless as qy
        services_root, = services
        service_receipt = qy.read_stage(services_root)
        leaves = None
        if centers:
            import TS_centers as ts

            center_root, = centers
            ch_root, = stages["ch-services"]
            service_receipt, leaves = ts.apply(center_root, services_root, service_receipt, ch_root)
        service_rooms = qy.mount_contacts(packaged, services_root, service_receipt, leaves=leaves)
    elif centers:
        raise ValueError("TS Center contacts require the QY scene layer")
    light_stage, name = LIGHT_STAGES[legacy]
    release_registry = None
    if not legacy and not stages.get(light_stage):
        raise ValueError("The release world needs the BC5 light stage (w11-sky-bc5)")
    for root in stages.get(light_stage, ()):
        world = world_root(stages, legacy)
        manifest = json.loads((world / "overlay-manifest.json").read_bytes())
        registry = child(packaged, manifest["registry_file"])
        base_registry = registry if legacy else child(world, manifest["registry_file"])
        if digest(base_registry) != manifest["registry_sha256"]:
            raise ValueError("Lighting base registry digest mismatch")
        body = lighting(base_registry.read_bytes(), manifest["area_id"])
        if not legacy:
            # Light the single-area world registry first (BC's patcher caps the row count), then take the union.
            body = combine(registries, body)
            if services:
                body = qy.filter_registry(body, service_rooms)
            if doors:
                from UF_doors import mount_rooms
                from UM_room_materials import mount as mount_room_materials

                body = mount_rooms(packaged, door_stage, body, add_table=lambda logical, source:
                                   add_table(tables, logical, 'uf-doors', source, door_stage.name))
                mount_room_materials(packaged, door_materials)
            if league_stage is not None:
                body = VC_league.mount_rooms(packaged, league_stage, body)
            check_release_world(packaged, manifest, body)
            if weather_source is not None:
                import RW_release_weather as rw

                body, weather = rw.compose(body, weather_source)
                layer.mkdir(parents=True, exist_ok=True)
                (layer / rw.DATA).write_bytes(weather)
            registry.parent.mkdir(parents=True, exist_ok=True)
        registry.unlink(missing_ok=True)
        registry.write_bytes(body)
        release_registry = body
        romfs = registry.parents[len(Path(manifest["registry_path"]).parts) - 1]
        light = root / (name + ".trlgt")
        overlay_member(light, romfs / "light/env" / name / light.name, digest(light))
    school = {"violet": "uva", "scarlet": "naranja"}[edition]
    for root in stages.get("w10-uniforms", ()):
        target = packaged / "mods" / f"W10H-{school}-uniforms/romfs"
        for rel, path in members(root / "spring-control/romfs"):
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, fit(dest))
    wardrobe = [root for key, roots in stages.items()
                if key == "w10-school-bags" or key.startswith("w10-sv-") for root in roots]
    if wardrobe:
        from SO2_mount import mount

        if edition != "violet":
            raise ValueError("The optional SV wardrobe requires Violet")
        mount(packaged / "mods/W10H-uva-uniforms/romfs", wardrobe)
    for root in stages.get("w25-gym-tests", ()):
        manifest = json.loads((root / "manifest.json").read_bytes())
        name = manifest["base_mod"]
        if not name or Path(name).name != name or name in (".", ".."):
            raise ValueError("Invalid W25 base mod")
        for member, row in manifest["files"].items():
            path = child(root / "romfs", member)
            rel = Path(member)
            if digest(path) != row["sha256"]:
                raise ValueError(f"W25 file differs from manifest: {rel}")
            if tables is not None and rel.as_posix() in W21_tables.TABLES:
                # row-level merge replaces the whole-file base check
                add_table(tables, rel.as_posix(), "w25-gym-tests", path, name)
                continue
            dest = fit(packaged / "mods" / name / "romfs" / rel)
            if member == 'script/lua/bin/release/event_ik/event_ik.blua' and 'ch_event_sha256' in manifest:
                dest = packaged / 'mods/ch-paldea-services/romfs' / rel
                if not dest.is_file() or digest(dest) != manifest['ch_event_sha256']:
                    raise ValueError('Combined gym menu requires the sealed CH service event')
                dest.unlink()
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                current = digest(dest)
                if current == row["sha256"]:
                    continue
                if current != row.get("dk"):
                    raise ValueError(f"Incompatible W25 replacements at {rel}")
                dest.unlink()
            os.link(path, dest)
        boss = manifest.get("progression", {}).get("boss")
        if boss:
            owner = child(packaged / "mods", boss["base_mod"])
            for member, row in boss["files"].items():
                dest = child(owner / "romfs", member)
                if (digest(dest) if dest.exists() else None) != row["before"]:
                    raise ValueError(f"PG boss base differs for {member}")
                overlay_member(child(root / "boss/romfs", member), dest, row["sha256"])
    chef_staged = stages.get('sq-chef-event', ())
    if chef_staged:
        import SQ_chef_stage as chef

        chef_event, = chef_staged
        chef_data, = stages['sq-chef-data']
        if tables is None or chef.FLAG not in tables:
            raise ValueError('Tera chef needs the W21 merged W7 table')
        add_table(tables, chef.FLAG, 'sq-chef-data', chef_data / chef.FLAG_FILE, chef.STAGE)
    if doors and (lighthouse := door_report.get('lighthouse_stopper')):
        from W7_sv_registration import append_rows, rows

        logical = W21_tables.FLAG_TABLE
        stock, = [source for owner, source, _ in tables[logical] if owner == W21_tables.FLAG_BASE_STAGE]
        raw = stock.read_bytes()
        flag = lighthouse['opening_flag']
        if flag not in rows(raw)[1]:
            registered = base / 'uv-opening-flags.bin'
            registered.write_bytes(append_rows(raw, [flag]))
            add_table(tables, logical, 'uf-doors', registered, door_stage.name)
    if tables:
        write_tables(packaged, tables, table_report, merge)
        check_single_holders(packaged, W21_tables.TABLES, "NPC or flag")
    if doors and door_report.get('artazon_stopper'):
        from UM_gate import FLAGS
        from W7_sv_registration import rows

        flag_table = fit(packaged / SPAWN_HOME / W21_tables.FLAG_TABLE)
        _, names = rows(flag_table.read_bytes())
        required = set(FLAGS.values())
        if lighthouse := door_report.get('lighthouse_stopper'):
            required.add(lighthouse['opening_flag'])
        if missing := required - set(names):
            raise ValueError(f'Door stoppers are missing merged flags: {sorted(missing)}')
    if chef_staged:
        chef.check_host(W21_launch.host_manifest(host['job']), packaged / SPAWN_HOME / chef.FLAG)
    for root in stages.get("cj-cries", ()):
        for rel, bank in cries(root).items():
            path = child(layer / W12 / "romfs", rel)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.unlink(missing_ok=True)
            path.write_bytes(bank)
    if final_text is not None:
        opening = next((root for root in stages.get('w19-items', ())
                        if root.name in ('items-03', 'items-04', 'items-07')), None)
        W21_layers.mount_final_text(final_text, packaged, layer, opening=opening)
    price_blob = None
    if services:
        lineups = None
        if stages.get("if-picker-ij"):
            import RR_picnic_goods as rr

            picker_root, = stages["if-picker-ij"]
            service_receipt, lineups, price_blob, recipes = rr.mount(
                packaged, layer, service_receipt, profile, source=sv_shop_source, picker_root=picker_root)
            qy.replace(layer / W21_launch.RECIPE_COPY, recipes)
        qy.mount_events(packaged, services_root, service_receipt, lineups)
        if centers:
            _, source_members, _ = ts.CH_services.read_stage(ch_root)
            source_mart = json.loads(source_members["mart.json"])
            ts.verify_stock((packaged / qy.BASE / qy.ch.LINEUP).read_bytes(), source_mart["items"])
    battle_stages, trial_stage = W21_layers.blueberry_battles(stages) if not legacy else ((), None)
    if battle_stages:
        import SL_encounters

        SL_encounters.mount(packaged, battle_stages, registry=release_registry, trial_root=trial_stage)
    for root in (stages.get("ut-team-star", ()) if not legacy else ()):
        import UT_team_star  # Opt-in (W21_UT_STAR=1): Segin base, composed on SL's tables.

        UT_team_star.mount(packaged, root, registry=release_registry)
    if league_stage is not None:
        import VC2_league

        league_mount = VC2_league.mount if league_stage.name == VC2_league.STAGE else VC_league.mount
        league_mount(packaged, league_stage, registry=release_registry)
    if chef_staged:
        chef.mount(packaged, chef_data, chef_event)
    if trainer_packs:
        trainer_packs(layer, packaged)
    for root in stages.get("se-tm-rewards", ()):
        import SE_tm_rewards

        SE_tm_rewards.mount(packaged, root)
    if animation_stock is None:
        if apply_w17 is None:
            from FO_refcheck import default_stock

            animation_stock = default_stock()
        else:
            animation_stock = ()
    animation_roots = W21_animation.roots_in(layer, packaged)
    counts, added = W21_animation.stage(animation_roots, layer / "mods" / W21_animation.MOD / "romfs",
                                         animation_stock, animation_fetch, animation_cast)
    if animation_fetch is not None:
        report = layer / 'host/w21-animation.json'
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps({'roots': counts, 'files': len(added),
                                      'za_cast_files': sum(owner.startswith('Z-A:') for owner, _ in added.values())},
                                     sort_keys=True), encoding='utf-8')
        print(f"W21 animation closure repaired {sum(row['repaired'] for row in counts.values())} "
              f"mounted graphs and added {len(added)} files")
    if apply_w17 is None:
        check_references([layer / W12 / "romfs", *sorted((packaged / "mods").glob("*/romfs"))])
    if digest(executable) != host_sha:
        raise ValueError("Selected host executable digest mismatch")
    destination = layer / "host/lasrecomp.exe"
    destination.parent.mkdir(exist_ok=True)
    os.link(executable, destination)
    for root in stages.get("tc-map-atlas", ()):   # TC: private map atlases -> host/map/<region>.bc1 (W21_launch seals the paths)
        for atlas in sorted((Path(root) / "host/map").glob("*.bc1")):
            (layer / "host/map").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(atlas, layer / "host/map" / atlas.name)
    if launch:   # JO: release module switches (host/launch-env.json) + their data, sealed with the host
        launch(layer, install, price_blob)
    if memory:   # WH: mods/wh-memory (config budget + app_memory_mb.txt the host reads), sealed with the rest
        memory(packaged)
    check_path_lengths((rel for source in (layer, packaged) for rel, _ in members(source)), install)
    if install.exists():
        seal = digest(install / 'inventory.json')
        record = verify(install, seal)
        expected = {str(rel): digest(path) for source in (layer, packaged)
                    for rel, path in members(source)}
        if record != dict(host=host, files=expected):
            raise ValueError('Existing sealed installation differs from the selected composition')
        W21_animation.verify_mount(install / 'mount', animation_stock)
    else:
        seal = publish(install, [layer, packaged], host,
                       validate_mount=lambda mount: W21_animation.verify_mount(mount, animation_stock))
    verify(install, seal)
    return seal


def reference_animation(stages, profile, state, private=None):
    """Stage the retained reference install's animation closure alongside its stack plan."""
    from FO_refcheck import default_stock
    from BI_items import IMAGES, read_members
    from sv_source import FIXTURE_ROMFS
    from W4_area_import import resolve
    import W21_animation

    with tempfile.TemporaryDirectory(dir=state) as scratch:
        base = Path(scratch)
        packaged = base / "packaged"
        legacy = legacy_world()
        tables = None if legacy else {}
        registries = map_packaged_mods(packaged, stages, profile, legacy, tables)
        for root in stages.get("ea-rooms", ()):
            map_rooms(packaged, root, None if legacy else registries, tables)
        mount_w24(packaged, stages, legacy, tables)
        roots = W21_animation.roots_in(packaged)
        mount_path = Path('mods') / W21_animation.MOD / 'romfs'
        romfs = packaged / mount_path
        stock = default_stock()
        repair_cast = None if private is None else partial(
            W21_animation.cast_events, packs=private / 'w24/chars2',
            read_za=partial(read_members, IMAGES['za'], optional=True))
        counts, added = W21_animation.stage(roots, romfs, stock, partial(resolve, image=FIXTURE_ROMFS), repair_cast)
        W21_animation.verify_mount(packaged, stock)
        result = {"roots": counts, "files": len(added),
                  "za_cast_files": sum(owner.startswith('Z-A:') for owner, _ in added.values())}
        if added:
            entries = [(path, hashlib.sha256(body).hexdigest()) for path, (_, body) in sorted(added.items())]
            key = hashlib.sha256(json.dumps(entries).encode()).hexdigest()[:24]
            target = state / "animation" / key
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                romfs.parent.rename(target)
            except FileExistsError:
                pass  # An identical reference handoff may have published concurrently.
            if {rel.as_posix(): digest(source) for rel, source in members(target / "romfs")} != dict(entries):
                raise ValueError("Changed W21 reference animation stage")
            result["romfs"] = str(target / "romfs")
            result["mount_path"] = mount_path.as_posix()
        return result


def issue_receipt(config, install, compass, seal):
    verify(install, seal)
    target = Path(config['production_receipt'])
    if not target.is_absolute() or target.resolve().drive.upper() != 'D:':
        raise ValueError('Set production_receipt to an absolute private D: path')
    if target.resolve().is_relative_to(install.resolve()):
        raise ValueError('The publisher receipt must be outside the sealed install')
    payload = {key: str(Path(config[key]).resolve(strict=True))
               for key in ('za_game_folder', 'sv_game_folder')}
    payload.update(install=str(install.resolve()), compass_profile=compass, seal=seal)
    if (install / 'mount' / W21_launch.NAME).is_file():   # JO: the sealed release launch env, for the launcher's Play
        payload['launch_env'] = W21_launch.read(install)['env']
    data = json.dumps(payload, sort_keys=True).encode()
    if target.exists() and target.read_bytes() == data:
        return
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        staged = Path(scratch) / 'receipt.json'
        staged.write_bytes(data)
        os.link(staged, target)


def install_dir(inp):
    """The sealed install root, kept short: the game drops files whose full path reaches 260 characters."""
    from W21_install import wardrobe_tag

    revision = "r5w" if getattr(inp, "sv_weather", False) else "r5"
    if getattr(inp, "sv_spawn_phase", False):
        revision = "r5sw" if revision == "r5w" else "r5sp"
    revision += wardrobe_tag(inp)
    if os.environ.get('LARECOMP_KP_TERA_CHEF') == '1':
        revision += 'c'
    if os.environ.get('W21_TS_CENTERS') == '1':
        revision += 't'
    if inp.edition == 'violet' and os.environ.get('LARECOMP_PU_DOOR') == '1':
        revision += 'd3'
    tier = getattr(inp, 'wh_tier', 'stock')   # WH: the machine-sized memory tier; another tier = another sealed install
    if tier != 'stock':
        import WH_memory_profile
        revision += f"m{list(WH_memory_profile.TIERS).index(tier)}"
    return inp.private / revision / f"{inp.edition[0]}{inp.id24()[:8]}{inp.profile[0]}"


def handoff(inp, steps):
    import MH_smoke as smoke
    import sv_source
    from W21_host import select_host
    from W21_install import PRIVATE, runtime_outputs, state_dir, verify_output
    from FO_refcheck import Stock
    from BI_items import read_members
    from W21_animation import cast_events

    if inp.fixture or inp.private.resolve() != PRIVATE.resolve():
        raise ValueError("Production handoff requires the configured private D: staging root")
    check_coverage(steps)
    stages = {}
    for key, selected in runtime_outputs(steps, inp).items():
        if any(not verify_output(out, deep=True)["ok"] for out in selected):
            raise ValueError(f"Missing or changed output for {key}")
        stages[key] = [out["path"] for out in selected]
    text_root, = stages["bh-handoff"]
    final_text = W21_layers.final_text_files(text_root, steps["bh-handoff"]["final_text"])
    host = select_host()
    if not host:
        raise ValueError("No verified merged host")
    host_plan = W21_launch.host_manifest(host['job'])
    door_gate = bool(stages.get('uf-doors'))
    if door_gate and 'LARECOMP_PU_DOOR' not in host_plan.get('module_switches', {}).get('pu-door', ()):
        raise ValueError('The selected W21 host must carry the PU door module')
    if door_gate:
        from UV_gate import check_host as check_door_host

        check_door_host(host_plan)
    league_gate = bool(stages.get('uu-league'))
    if league_gate:
        from VC_gate import check_host as check_league_host

        check_league_host(host_plan)
    chef_env = None
    if stages.get('sq-chef-event'):
        import SQ_chef_stage as chef

        chef.check_host(W21_launch.host_manifest(host['job']))
        chef_env = chef.launch_env()
    weather = getattr(inp, "sv_weather", False)
    if weather and not W21_launch.host_manifest(host).get("module_switches", {}).get("rw-weather"):
        raise ValueError("The selected W21 host must carry the RW weather module")
    route = smoke.av.pinned(smoke.ROUTE, smoke.ROUTE_SHA)
    stack = dict(route["stack"], host=host)
    stock = smoke.av.pinned(smoke.av.STOCK / "build-receipt.json", stack["stock_receipt_sha256"])
    executable, host_sha = smoke.av.selected_host(stack, stock)
    state = state_dir(inp)
    state.mkdir(parents=True, exist_ok=True)
    os.environ.update(AY_CONFIG=str(inp.config), AY_LAUNCHER_ROOT=str(inp.launcher))
    os.environ.pop("BX_SV_FIXTURE", None)
    from W4_area_import import resolve

    za, sv = sv_source.game_paths(inp.config, inp.launcher)
    if sv.edition != inp.edition:
        raise ValueError(f"Expected {inp.edition}, launcher source is {sv.edition}")
    shop_source = sv_source.Source(sv.edition, sv.romfs, sv)
    spawn_masks = None
    if getattr(inp, "sv_spawn_phase", False):
        from SM_spawn_phase import roster_masks

        spawn_masks = roster_masks(shop_source, inp.profile, partial=inp.partial)
    import WH_memory_profile as wh   # WH: the memory allowance is picked on the installing machine (user, 2026-12-03)
    inp.wh_tier, memory = wh.release_tier(executable, read_members(za.romfs, [wh.REL], launcher=inp.launcher)[wh.REL])
    install = install_dir(inp)
    install.parent.mkdir(parents=True, exist_ok=True)
    scratch = tempfile.mkdtemp(dir=state)
    try:
        seal = publish_runtime(Path(scratch), install, stages, inp.edition, inp.profile,
                               host, executable, host_sha, table_report=state / "w21-table-merge.json",
                               final_text=final_text, sv_shop_source=shop_source,
                               weather_source=shop_source if weather else None,
                               spawn_masks=spawn_masks, memory=memory,
                               animation_stock=Stock([za.romfs, za.dlc]),
                               animation_fetch=partial(resolve, image=shop_source.romfs),
                               animation_cast=partial(cast_events, packs=inp.private / 'w24/chars2',
                                                      read_za=partial(read_members, za.romfs, optional=True,
                                                                      launcher=inp.launcher)),
                               launch=lambda layer, root, prices: W21_launch.write(layer, root, steps, prices,
                                                                                    chef_env=chef_env,
                                                                                    host_plan=host_plan,
                                                                                    door_gate=door_gate,
                                                                                    league_gate=league_gate))
        if W21_launch.read(install)['env'].get('LARECOMP_CV_SIDECAR') != '1':
            raise ValueError("Release launch env must set LARECOMP_CV_SIDECAR=1")
        issue_receipt(json.loads(inp.config.read_text(encoding='utf-8-sig')), install, inp.compass, seal)
        return seal
    finally:
        shutil.rmtree(long_name(scratch))   # composed members can pass MAX_PATH


def check_order():
    order = (W12_STAGE, *PACKAGED_MODS, "w25-gym-tests")
    for stage in ("w6t-trainers", "w6c-trainers", "w25-gym-tests"):
        assert order.index(W12_STAGE) < order.index("w16-behavior") < order.index(stage)


def check_paths_and_lineage():
    from types import SimpleNamespace

    private = Path("D:/Games/Paldea/pc-agent-20261114/private")
    for edition, profile in (("violet", "compass"), ("scarlet", "stock")):
        inp = SimpleNamespace(private=private, edition=edition, profile=profile, id24=lambda: "0" * 24)
        assert len(os.path.abspath(install_dir(inp))) <= ASSUMED_ROOT
    deep = "mods/w5dk1w/romfs/" + "a" * (GAME_LIMIT - 1 - ASSUMED_ROOT - len("/mount/mods/w5dk1w/romfs/"))
    check_path_lengths([Path(deep)], "D:/x")
    for rel, root in ((deep + "a", "D:/x"), (deep, "D:/" + "r" * ASSUMED_ROOT)):
        try:
            check_path_lengths([Path(rel)], root)
        except ValueError:
            continue
        raise AssertionError("Accepted an installed path over the limit")
    newer = table_lineage()
    assert newer("cv-wrlv", "cl-wrlv") and newer("w25-gym-tests", "w6t-wrlv") and newer("w24-npcs-sv", "ch-wrlv")
    assert not newer("w6c-wrlv", "w6t-wrlv") and not newer("w25-gym-tests", "w24-npcs-sv")
    assert newer("w24-npcs-sv", "w25-gym-tests") and newer("w24-npcs-sv", "w6t-wrlv")
    with tempfile.TemporaryDirectory(dir="D:/Games/Paldea/temp") as directory:
        # staged sources and the composed tree may pass MAX_PATH while the install does not
        base = Path(directory)
        source = base / ("s" * 120) / ("t" * 120)
        member = fit(source / "deep.bin")
        try:
            member.parent.mkdir(parents=True)
            member.write_bytes(b"deep")
            (rel, found), = members(source)
            assert rel == Path("deep.bin") and digest(found) == hashlib.sha256(b"deep").hexdigest()
        finally:
            shutil.rmtree(long_name(base / ("s" * 120)))


def check():
    W21_tables.check()
    W21_launch.check()
    check_paths_and_lineage()
    W21_layers.check(packaged=PACKAGED_MODS)   # LB: layer overlap rules; an open conflict may not be mounted
    check_order()
    check_registry_union()
    for edition, compass, legacy in (("violet", True, False), ("scarlet", False, False), ("violet", True, True)):
        check_fixture(edition, compass, legacy)
    check_release_guard()


def check_registry_union():
    def row(name, light=""):
        return {"areaInfo": {"areaName": name, "lightFile_p1": light}}

    ancestors = {"dy": {"ce"}, "ea": {"ce"}}
    ce = [row("t1"), row("p1_wrld"), row("p1_msc1"), row("p1_acad")]
    got = union_rows([("ce", ce), ("dy", [row("p1_msc1", "bc5"), row("p1_dm00")]),
                      ("ea", [row("p1_msc1"), row("p1_az01")])], ancestors, {"t1": row("t1")})
    assert got == [row("p1_msc1", "bc5"), row("p1_acad"), row("p1_dm00"), row("p1_az01")], got
    for sources in ([("dy", [row("p1_x", "a")]), ("ea", [row("p1_x", "b")])], [("ce", [row("t1", "edited")])]):
        try:
            union_rows(sources, ancestors, {"t1": row("t1")})
        except ValueError:
            continue
        raise AssertionError(f"Registry union accepted {sources}")


def check_release_guard():
    """HB: a release world refuses split test area rows, the region border watcher and a non-p1_wrlv area."""
    with tempfile.TemporaryDirectory(dir="D:/Games/Paldea/temp") as directory:
        packaged = Path(directory)
        exefs = packaged / "mods/host-extra/exefs"
        exefs.mkdir(parents=True)
        (exefs / "main.npdm").write_bytes(b"plain")
        good = {"area_id": RELEASE_AREA}
        check_release_world(packaged, good, b"\x07\x00\x00\x00p1_wrlv\x00\x07\x00\x00\x00p1_msc1\x00")
        for manifest, body in ((good, b"p1_mesa\x00"), (good, b"p1_t03_04\x00"), (good, b"p1_wrld\x00"),
                               ({"area_id": "p1_wrld"}, b"")):
            try:
                check_release_world(packaged, manifest, body)
            except ValueError:
                continue
            raise AssertionError(f"Release guard accepted {manifest} {body}")
        (exefs / "subsdk9").write_bytes(b"..LARECOMP_QA_W4_CROSS=p1_rg02@5000..")
        try:
            check_release_world(packaged, good, b"")
        except ValueError as exc:
            assert "border watcher" in str(exc)
        else:
            raise AssertionError("Release guard accepted the region border watcher")


def check_coverage(steps):
    from W21_install import SV_WARDROBE

    handled = set(PACKAGED_MODS + NO_RUNTIME_OUTPUT) | {
        "se-tm-rewards", "sl-encounters", "uu-league", "sq-chef-data", "sq-chef-event",
        W12_STAGE, "w17-dex", "bh-handoff", "w10-uniforms", "w10-school-bags", "w25-gym-tests",
        "w11-lighting", "w11-sky-bc5", "cj-cries", "w24-npcs", "ea-rooms",
        "sn-fly",  # Optional staged output until a host label consumes it.
        "un-titans",  # Opt-in field QA stage.
        "tc-map-atlas",  # TC: map atlases copied into host/map by publish_runtime
        "ts-centers",
        "uf-doors", "um-city-materials",
        "ut-team-star",  # Opt-in Segin base, composed after SL.
    } | set(W21_layers.LAYER_STEPS) | {f"w10-sv-{category}" for category in SV_WARDROBE}
    if handled != set(steps):
        raise ValueError(f"Stage graph differs from runtime mapping: {sorted(handled ^ set(steps))}")


def check_fixture(edition, compass, legacy=False):
    import W21_animation
    from W21_install import Inputs, load_steps, outputs

    with tempfile.TemporaryDirectory(dir="D:/Games/Paldea/temp") as directory:
        base = Path(directory)
        inp = Inputs(edition, True, compass, False, private=base)
        _, steps = load_steps()
        check_coverage(steps)
        stages = {key: [row["path"] for row in outputs(step, inp)] for key, step in steps.items()}
        # These paths need private assets or event bytecode outside this synthetic fixture.
        for key in ("sl-encounters", "uu-league", "w10-school-bags", "sq-chef-data", "sq-chef-event", "ts-centers", "uf-doors",
                    "um-city-materials", "ut-team-star",
                    *(key for key in stages if key.startswith("w10-sv-"))):
            stages[key] = []
        rewards, = stages["se-tm-rewards"]
        rewards.mkdir(parents=True)
        (rewards / "manifest.json").write_text('{"rewards": []}', encoding="utf-8")
        source, = stages[W12_STAGE]
        assert source.name == "w12-sv-pokemon-03-b"
        table = source / PERSONAL
        table.parent.mkdir(parents=True)
        table.write_bytes(b"before")
        (source / "mod.json").write_text("{}")
        (source / "manifest.json").write_text("{}")
        mounted_files = {}
        for roots in (stages["w12-pokemon"][1:], stages["w12-ogerpon-textures"]):
            root, = roots
            relative = f"romfs/fixture/{root.name}.bntx"
            texture = root / relative
            texture.parent.mkdir(parents=True)
            texture.write_bytes(b"BNTX")
            (root / "overlay-manifest.json").write_text(json.dumps({"files": [
                {"relative_file": relative, "sha256": digest(texture)}]}))
            mounted_files[W12 / relative] = texture
        uniform, = stages["w10-uniforms"]
        sample = uniform / "spring-control/romfs/uniform.bin"
        sample.parent.mkdir(parents=True)
        sample.write_bytes(b"uniform")
        school = "uva" if edition == "violet" else "naranja"
        mounted_files[Path(f"mods/W10H-{school}-uniforms/romfs/uniform.bin")] = sample
        previous = None
        # Exercise incompatible historical sibling stages as well as the current output.
        stages["w25-gym-tests"].append(base / "fixture-w25-sibling")
        for index, root in enumerate(stages["w25-gym-tests"]):
            sample = root / "romfs/course.bin"
            sample.parent.mkdir(parents=True)
            sample.write_bytes(bytes([index]))
            (root / "manifest.json").write_text(json.dumps({
                "base_mod": "fixture-gym", "files": {"course.bin": {"sha256": digest(sample), "dk": previous}}}))
            previous = digest(sample)
            mounted_files[Path("mods/fixture-gym/romfs/course.bin")] = sample
        for stage in packaged_mods(legacy):
            for i, root in enumerate(packaged_roots(stage, stages[stage], inp.profile)):
                rel = Path("mods") / f"{stage}-{i}" / "romfs/test.bin"
                path = root / rel
                path.parent.mkdir(parents=True)
                path.write_bytes(b"fixture")
                mounted_files[rel] = path
        service, = stages['ch-services' if legacy else 'ch-wrlv']
        event = 'script/lua/bin/release/event_ik/event_ik.blua'
        event_rel = Path('mods/ch-paldea-services/romfs') / event
        service_event = service / event_rel
        service_event.parent.mkdir(parents=True)
        service_event.write_bytes(b'CH event fixture')
        gym = stages['w25-gym-tests'][0]
        combined_event = gym / 'romfs' / event
        combined_event.parent.mkdir(parents=True)
        combined_event.write_bytes(b'CH and W25C event fixture')
        gym_manifest = gym / 'manifest.json'
        record = json.loads(gym_manifest.read_bytes())
        record['ch_event_sha256'] = digest(service_event)
        record['files'][event] = dict(sha256=digest(combined_event))
        gym_manifest.write_text(json.dumps(record))
        mounted_files[event_rel] = combined_event
        world = world_root(stages, legacy)
        world_mod = Path("mods") / f"{LEGACY_WORLD_STAGE if legacy else WORLD_STAGE}-0"
        graph = "fixture/scene.tracn"
        companion = "fixture/scene.tracs"
        clip = "fixture/move.tranm"
        detector = "fixture/scene.trmdt"
        events = "fixture/steps.trmdd"
        graph_path = world / world_mod / "romfs" / graph
        graph_path.parent.mkdir(parents=True)

        def reference(logical):
            name = Path(logical).name.encode()
            return len(name).to_bytes(4, "little") + name + b"\0"

        graph_path.write_bytes(reference(companion) + reference(detector))
        (graph_path.parent / Path(detector).name).write_bytes(reference(events))
        assets = {companion: reference(clip), clip: b"animation clip", events: b"motion events"}

        def fixture_animations(paths):
            return {path: (edition, assets[path], None) for path in paths}

        code = world / world_mod / "exefs/fixture.bin"
        code.parent.mkdir()
        code.write_bytes(b"exefs")
        mounted_files[code.relative_to(world)] = code
        old_scene = world / world_mod / "romfs/scene.bin"
        old_scene.write_bytes(b"base scene")
        ao, = stages["w5-ao" if legacy else "w5-wrlv"]
        patch = ao / "w4-area-patch/scene.bin"
        patch.parent.mkdir()
        patch.write_bytes(b"edited scene")
        (ao / "overlay-manifest.json").write_text(json.dumps({"w4_area_patch": [{
            "logical_path": "scene.bin", "relative_file": "w4-area-patch/scene.bin",
            "replaces_sha256": digest(old_scene), "sha256": digest(patch)}]}))
        mounted_files[old_scene.relative_to(world)] = patch
        registry = world_mod / "romfs" / REGISTRY_NAME
        (world / registry).write_bytes(b"world")
        # Another stage's own whole registry: a release unites it, never hard-links it.
        doors, = stages["ce-doors" if legacy else "ce-wrlv"]
        other = doors / ("mods/ce-doors-0/romfs" if legacy else "mods/ce-wrlv-0/romfs") / REGISTRY_NAME
        if not legacy:
            other.write_bytes(b"doors")
        (world / "overlay-manifest.json").write_text(json.dumps({
            "area_id": "p1_wrld" if legacy else RELEASE_AREA, "registry_file": registry.as_posix(),
            "registry_sha256": digest(world / registry), "registry_path": REGISTRY_NAME}))
        light_stage, light_name = LIGHT_STAGES[legacy]
        light, = stages[light_stage]
        light.mkdir(parents=True)
        (light / f"{light_name}.trlgt").write_bytes(b"light")
        mounted_files[world_mod / "romfs/light/env" / light_name / f"{light_name}.trlgt"] = light / f"{light_name}.trlgt"
        npc, cast = stages["w24-npcs"]
        placement = "world/placement_npc_spawner_data_array.bin"
        qa_only = npc / "mods/npc/romfs" / placement
        qa_only.parent.mkdir(parents=True)
        qa_only.write_bytes(b"base")
        # release: the cast's base is another mounted mod; the v1 overlay is not mounted at all
        cast_mod = Path("mods/npc" if legacy else "mods/ch-wrlv-0")
        old = qa_only if legacy else stages["ch-wrlv"][0] / cast_mod / "romfs" / placement
        if not legacy:
            old.parent.mkdir(parents=True, exist_ok=True)
            old.write_bytes(b"base")
        new = cast / "romfs" / placement
        new.parent.mkdir(parents=True)
        new.write_bytes(b"cast")
        (cast / "sv-manifest.json").write_text(json.dumps({
            "base_tables_sha256": {"placement": digest(old)}, "files": {placement: {"sha256": digest(new)}}}))
        mounted_files[cast_mod / "romfs" / placement] = new
        room, = stages["ea-rooms"]
        chunk = room.parent / "chunk"
        sample = chunk / "romfs/interior.bin"
        sample.parent.mkdir(parents=True)
        sample.write_bytes(b"room")
        receipt = chunk / "manifest.json"
        receipt.write_text(json.dumps({"files": {"interior.bin": {"sha256": digest(sample)}}}))
        room.mkdir()
        before, files = {}, {}
        if not legacy:
            reg = room / "romfs" / REGISTRY_NAME
            reg.parent.mkdir()
            reg.write_bytes(b"rooms")
            before, files = {REGISTRY_NAME: "0" * 64}, {REGISTRY_NAME: {"sha256": digest(reg)}}
        (room / "manifest.json").write_text(json.dumps({
            "chunks": {"chunk": digest(receipt)}, "before": before, "files": files,
            "registry": f"mods/violet-station-assets/romfs/{REGISTRY_NAME}"}))
        mounted_files[Path("mods/violet-station-assets/romfs/interior.bin")] = sample
        install = base / "install"
        exe = base / "lasrecomp.exe"
        exe.write_bytes(b"host fixture")
        def fixture_dex(data):
            assert not (base / "packaged").exists(), "W12 must precede W16 and trainer layers"
            (data / W12 / PERSONAL).write_bytes(b"after")

        # NPC and flag tables: the world rule keeps every copy out and mounts the one merged result.
        flag = W21_tables.FLAG_TABLE
        if not legacy:
            for stage, body in (("w7-flags", b"w7"), ("ch-wrlv", b"ch")):
                copy = stages[stage][0] / f"mods/{stage}-0/romfs" / flag
                copy.parent.mkdir(parents=True)
                copy.write_bytes(body)
            copy = gym / "romfs" / flag
            copy.parent.mkdir(parents=True)
            copy.write_bytes(b"gym")
            record = json.loads(gym_manifest.read_bytes())
            record["files"][flag] = dict(sha256=digest(copy), dk="0" * 64)
            gym_manifest.write_text(json.dumps(record))

        def fixture_merge(inputs, newer, report):
            return {logical: b"+".join(path.read_bytes() for _, path in rows) for logical, rows in inputs.items()}

        united = []

        def fixture_combine(sources, world_body):
            united[:] = [(s, body) for s, body in sources if s != WORLD_STAGE]
            return world_body + b"".join(b"+" + body for _, body in united)

        publish_runtime(base, install, stages, inp.edition, inp.profile, {"job": "fixture"}, exe,
                        digest(exe), fixture_dex,
                        cries=lambda root: {"audio/fixture.bank": b"cry"},
                        lighting=lambda body, area: body + area.encode() + b"-lit", legacy=legacy,
                        combine=fixture_combine, merge=fixture_merge, animation_fetch=fixture_animations)
        anim_root = install / "mount/mods" / W21_animation.MOD / "romfs"
        assert all((anim_root / name).read_bytes() == data for name, data in assets.items())
        report = json.loads((install / 'mount/host/w21-animation.json').read_bytes())
        assert report['roots'][world_mod.name] == {'graphs': 1, 'repaired': 1}
        assert report['files'] == 3
        assert (install / "mount" / world_mod / "romfs" / graph).samefile(graph_path)

        if edition == 'violet' and not legacy:
            from unittest.mock import patch

            with patch('FO_refcheck.default_stock', return_value=()), \
                    patch('W4_area_import.resolve', side_effect=lambda paths, **kwargs: fixture_animations(paths)):
                reference = reference_animation(stages, inp.profile, base)
                assert reference == reference_animation(stages, inp.profile, base)
            assert reference['mount_path'] == f'mods/{W21_animation.MOD}/romfs'
            assert all((Path(reference['romfs']) / name).read_bytes() == data for name, data in assets.items())

            mounted = install / 'mount'
            missing_companion = anim_root / events
            saved_companion = base / 'saved-animation'
            missing_companion.rename(saved_companion)
            try:
                publish(base / 'bad-mount', [mounted], {},
                        validate_mount=lambda mount: W21_animation.verify_mount(mount, ()))
            except ValueError as exc:
                assert str(exc) == f'Missing staged animation dependency: {events}'
            else:
                raise AssertionError('Published a mount without the staged companion')
            finally:
                saved_companion.rename(missing_companion)
            assert not (base / 'bad-mount').exists()

        missing = base / "no-animation"
        missing.mkdir()
        try:
            publish_runtime(missing, missing / "install", stages, edition, inp.profile, {}, exe,
                            digest(exe), apply_w17=lambda data: None,
                            cries=lambda root: {"audio/fixture.bank": b"cry"},
                            lighting=lambda body, area: body, legacy=legacy,
                            combine=fixture_combine, merge=fixture_merge)
        except ValueError as exc:
            assert str(exc) == f"Missing staged animation dependency: {companion}"
        else:
            raise AssertionError("Published without a required animation companion")
        assert not (missing / "install").exists()
        if not legacy:
            holders = [p for p in (install / "mount/mods").glob("*/romfs/" + flag)]
            assert holders == [install / "mount" / SPAWN_HOME / flag], holders
            assert holders[0].read_bytes() == b"w7+ch+gym"
        lit = b"world" + (b"p1_wrld" if legacy else RELEASE_AREA.encode()) + b"-lit"
        if not legacy:
            lit += b"+doors+rooms"
            assert [s for s, _ in united] == ["ce-wrlv", "ea-rooms"]
        assert list((install / "mount").rglob(REGISTRY_NAME)) == [install / "mount" / registry]
        assert (install / "mount" / registry).read_bytes() == lit
        assert (world / registry).read_bytes() == b"world"
        assert (install / "mount" / W12 / "romfs/audio/fixture.bank").read_bytes() == b"cry"
        assert (install / "mount/host/lasrecomp.exe").samefile(exe)
        for rel, path in mounted_files.items():
            assert (install / "mount" / rel).samefile(path)
        mounted = install / "mount" / W12
        assert table.read_bytes() == b"before"
        assert (mounted / PERSONAL).read_bytes() == b"after"
        assert (mounted / "mod.json").samefile(source / "mod.json")
        assert not (mounted / "manifest.json").exists()
        # A sibling W25 replacement based on a different revision must never publish.
        last = stages["w25-gym-tests"][-1] / "manifest.json"
        conflicting = json.loads(last.read_bytes())
        conflicting["files"]["course.bin"]["dk"] = "0" * 64
        last.write_text(json.dumps(conflicting))
        trial = base / "conflict"
        trial.mkdir()
        try:
            publish_runtime(trial, trial / "install", stages, edition, inp.profile, {}, exe,
                            digest(exe), apply_w17=lambda data: None, lighting=lambda body, area: body,
                            legacy=legacy, combine=fixture_combine, merge=fixture_merge)
        except ValueError as exc:
            assert "Incompatible W25 replacements" in str(exc)
        else:
            raise AssertionError("Published incompatible W25 files")
        assert not (trial / "install").exists()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True)
    parser.parse_args()
    check()
    print("W12 alias, isolated W17 edit and sealed publication fixture passed")
