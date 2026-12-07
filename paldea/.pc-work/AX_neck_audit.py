"""Audit neck-skin provenance in the retained W10 layer and unmodified controls."""

from collections import Counter
import json
from pathlib import Path, PurePosixPath
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

from AE_player_fit import (
    AB_SHA, CAP, LODS, OUTPUT, SV_IMAGE, WEIGHT, XYZ, ZA_IMAGE, ZA_SKEL, _Budget,
    check, child_rows, data_root, declared_stream, digest, direct_strings,
    material_links, native_template, read_pairs, read_pinned, references, rig_worlds,
    stock_stem, stream_layout, sv_members, variant_stem, za_members,
)
from AE_player_fit_qa import RECEIPT_SHA
from za_academy_receptionist_head_fit import signed_joint
from violet_scene_stage import source_stamp


def skin_options(raw, budget):
    result = {}
    for option in child_rows(data_root(raw, budget), 2):
        props = {direct_strings(p)[0]: p for p in child_rows(option, 3)}
        if "color_skin" not in props:
            continue
        color = props["color_skin"].child(10, required=True)
        result[direct_strings(option)[0]] = {
            "materials": references(option, 1),
            "mesh_selectors": [direct_strings(r)[0] for r in child_rows(option, 2)],
            "skin_materials": [direct_strings(r)[0] for r in child_rows(color, 1)],
            "properties": list(props),
            "lower_body_property_slot_8": {
                name: prop.scalar(8, "I")
                for name, prop in props.items() if name in ("type_lwb", "apply_lwb")
            },
        }
    check("normal" in result, "The default outfit mode has no explicit skin control")
    return result


def mesh_skin(mesh, buffer, leaf, skin_materials, joints, budget):
    rows = child_rows(data_root(mesh, budget), 1)
    pairs = read_pairs(mesh, buffer, budget, expected=len(rows),
                       buffer_name=leaf.encode("ascii"), stream_limit=CAP)
    skin = []
    for row, (name, parts, streams) in zip(rows, pairs, strict=True):
        decl, = child_rows(row, 3)
        stride, fields = declared_stream(decl)
        layouts = [layout for width in (2, 4) if (layout := stream_layout(parts, streams, 0, width))]
        check(len(layouts) == 1 and layouts[0][2] == stride, f"Ambiguous mesh layout for {name!r}")
        indices, vertices, _, spans = layouts[0]
        cloth_indices = {i for start, count, mat in spans if mat.decode() not in skin_materials
                         for i in indices[start:start + count]}
        for start, count, mat in spans:
            material = mat.decode("ascii")
            if material not in skin_materials:
                continue
            check(tuple(fields[k][0] for k in ((1, 0), (7, 0), (8, 0))) == (51, 22, 39),
                  f"Unexpected position or weights declaration for {name!r}")
            pos, ids, weights = (fields[k][1] for k in ((1, 0), (7, 0), (8, 0)))
            used = set(indices[start:start + count])
            y = [XYZ.unpack_from(vertices, i * stride + pos)[1] for i in used]
            active = Counter()
            for i in used:
                at = i * stride
                for joint, weight in zip(vertices[at + ids:at + ids + 4],
                                         WEIGHT.unpack_from(vertices, at + weights), strict=True):
                    if weight:
                        active[joint] += weight
            skin.append({
                "mesh": name.decode("ascii"), "material": material, "triangles": count // 3,
                "named_skin": material.endswith("_skin"),
                "vertices": len(used), "shared_cloth_indices": len(used & cloth_indices),
                "rest_y_range": [round(min(y), 5), round(max(y), 5)],
                "highest_weight_joints": [(joints.get(joint, f"unresolved:{joint}"), weight)
                                          for joint, weight in active.most_common(5)],
                "unresolved_joint_ids": sorted(active.keys() - joints.keys()),
            })
    check(skin, f"No indexed skin groups in {leaf}")
    return skin


def outfit_skeleton(stem, model, budget):
    literal = direct_strings(data_root(model, budget)).get(2)
    if literal:
        check(PurePosixPath(literal).name == literal and literal.endswith(".trskl"),
              f"Unexpected outfit skeleton reference in {stem}")
        return str(PurePosixPath(stem).parent / literal)


def outfit(stem, load, joints, budget):
    skeleton_path = outfit_skeleton(stem, load(stem + ".trmdl"), budget)
    if skeleton_path:
        auxiliary = data_root(load(skeleton_path), budget)
        first = auxiliary.scalar(4, "I")
        names = {first + index: direct_strings(node)[0] for node in child_rows(auxiliary, 1)
                 if (index := signed_joint(node)) >= 0}
        check(not (joints.keys() & names.keys()), f"Outfit skeleton collides with the base rig in {stem}")
        joints = joints | names
    material_map = load(stem + ".trmmt")
    options = skin_options(material_map, budget)
    normal = options["normal"]
    mat_leaf, = normal["materials"]
    material = load(str(PurePosixPath(stem).parent / mat_leaf))
    links = material_links(material, budget)
    names = set(normal["skin_materials"])
    check(names <= set(links["material_names"]), f"Missing declared skin material in {stem}")
    row_names = [direct_strings(r) for r in child_rows(data_root(material, budget), 1)]
    lods = {}
    for suffix in LODS:
        mesh, buf = (load(stem + suffix + ext) for ext in (".trmsh", ".trmbf"))
        lods[suffix or "lod0"] = {
            "mesh_sha256": digest(mesh), "buffer_sha256": digest(buf),
            "skin": mesh_skin(mesh, buf, Path(stem + suffix + ".trmbf").name, names, joints, budget),
        }
    return {
        "material_map_sha256": digest(material_map), "material_sha256": digest(material),
        "options": options, "skin_material_rows": [row for row in row_names if row.get(0) in names],
        "skin_texture_references": [row for row in links["typed_texture_bindings"] if row["material"] in names],
        "lods": lods,
    }


def index_fingerprint(stem, load, budget):
    mesh, buffer = (load(stem + ext) for ext in (".trmsh", ".trmbf"))
    pairs = read_pairs(mesh, buffer, budget, expected=len(child_rows(data_root(mesh, budget), 1)),
                       buffer_name=PurePosixPath(stem + ".trmbf").name.encode("ascii"), stream_limit=CAP)
    return [(parts, digest(streams[0])) for _, parts, streams in pairs]


def main():
    stamps = {image: source_stamp(image) for image in (SV_IMAGE, ZA_IMAGE)}
    raw = (OUTPUT / "receipt.json").read_bytes()
    check(digest(raw) == RECEIPT_SHA, "AE receipt changed")
    receipt = json.loads(raw)

    def staged(path, layer="academy-additive"):
        entry = receipt["layers"][layer][path]
        source = (OUTPUT / layer / "romfs" / path).read_bytes()
        check((len(source), digest(source)) == (entry["size"], entry["sha256"]), f"AE file changed: {path}")
        return source

    budget = _Budget()
    budget.deadline = monotonic() + 65
    stock = sorted({native_template(body, season).removesuffix(".trmmt")
                    for body in ("p1", "p2") for season in range(4)})
    paths = [stem + ext for stem in stock for ext in
             (".trmdl", ".trmmt", *(lod + suffix for lod in LODS for suffix in (".trmsh", ".trmbf")))]
    native = za_members([ZA_SKEL, *paths], budget)
    mat_paths = set()
    for stem in stock:
        normal = skin_options(native[stem + ".trmmt"], budget)["normal"]
        mat_leaf, = normal["materials"]
        mat_paths.add(stem.rsplit("/", 1)[0] + "/" + mat_leaf)
        if skeleton_path := outfit_skeleton(stem, native[stem + ".trmdl"], budget):
            mat_paths.add(skeleton_path)
    native.update(za_members(sorted(mat_paths), budget))
    check(digest(native[ZA_SKEL]) == receipt["rigs"]["za"], "Z-A skeleton changed")
    joints = {i: name for name, (i, _) in rig_worlds(data_root(native[ZA_SKEL], budget), {}).items() if i >= 0}
    rows = read_pinned("chatgpt/AB/wardrobe_skus_01.json", AB_SHA)["sku_rows"]
    controls = {Path(stem).parent.name: outfit(stem, native.__getitem__, joints, budget) for stem in stock}
    source_stems = {k: v["model"].removesuffix(".trmdl") for k, v in receipt["uniforms"].items()}
    original = sv_members([s + lod + ext for s in source_stems.values() for lod in LODS
                           for ext in (".trmsh", ".trmbf")])
    retained = {}
    spring_control = {}
    for key in receipt["uniforms"]:
        body, season = key.split(":")
        fitted_stem = variant_stem(body, int(season))
        retained[key] = outfit(fitted_stem, staged, joints, budget)
        for lod in LODS:
            check(index_fingerprint(source_stems[key] + lod, original.__getitem__, budget)
                  == index_fingerprint(fitted_stem + lod, staged, budget),
                  f"Material spans or index stream changed at {key}{lod}")
        if season == "0":
            control = outfit(stock_stem(body), lambda path: staged(path, "spring-control"), joints, budget)
            check(all(v["buffer_sha256"] == retained[key]["lods"][lod]["buffer_sha256"]
                      for lod, v in control["lods"].items()), "Test and additive Spring buffers differ")
            spring_control[body] = control
    check(len(retained) == 8 and len(controls) == 6 and len(rows) == 1694, "Audit coverage changed")
    check(stamps == {image: source_stamp(image) for image in stamps}, "Local inputs changed during audit")
    print(json.dumps({"ae_receipt_sha256": RECEIPT_SHA, "ab_sha256": AB_SHA,
                      "ab_categories": Counter(row["dressup"] for row in rows),
                      "original_material_spans_and_index_streams_match": True,
                      "retained": retained, "spring_control": spring_control, "stock": controls}, sort_keys=True))


if __name__ == "__main__":
    main()
