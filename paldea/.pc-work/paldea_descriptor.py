"""Task046's two descriptor subsets, from supplied immutable decoded bytes only.

No files, archives, codecs or runtime services are accessed. The optional predicate
must be a bounded in-memory one-hop lookup: (root_index, exact_reference_bytes)
-> bool, with no dependency opens. Neither parsing nor that lookup supplies root
provenance, a format version, a complete schema or engine/rig/material compatibility.
"""
from __future__ import annotations

import math
import re
from time import monotonic

from paldea_flat_reader import Reader, SchemaError


MAX_ROOTS, MAX_ROOTS_PER_KIND = 4, 2
MAX_BYTES, MAX_TOTAL_BYTES = 4 << 20, 16 << 20
MAX_OBJECTS, MAX_MESHES, MAX_STRING_BYTES = 256, 64, 1024
MAX_LOD_VALUES, MAX_SECONDS = 8, 120
LOD_TYPE = b"trinity_ModelLodSetting"
CULL_TYPE = b"trinity_ModelCullingSetting"
LOD_REFERENCE = re.compile(rb"_lod[0-9]+\.trmsh$")


class DescriptorError(ValueError):
    """A fixed diagnostic code, never input strings, values or paths."""


class _Budget:
    def __init__(self):
        self.deadline = monotonic() + MAX_SECONDS

    def check(self):
        if monotonic() > self.deadline:
            raise DescriptorError("elapsed_limit")


class _Reader(Reader):
    def __init__(self, data: memoryview, budget: _Budget):
        # Reuse strict span/alignment/vtable operations, not the BFBS-only header.
        # Views originate only in immutable bytes and remain inside their nested buffer.
        self.data, self.budget = data, budget
        self.tables, self.raw_strings = {}, {}
        self.vector_items = 0
        self.root = self.table(self.indirect(0))

    def check(self, at: int, width: int):
        self.budget.check()
        super().check(at, width)

    def table(self, at: int):
        table = super().table(at)
        vtable = at - self.unpack("i", at)
        size = self.unpack("H", vtable)
        if vtable < at + table.byte_size and at < vtable + size:
            raise DescriptorError("overlapping_table_header")
        return table

    def raw_string(self, at: int) -> bytes:
        if at not in self.raw_strings:
            size = self.unpack("I", at)
            if not 0 < size <= MAX_STRING_BYTES:
                raise DescriptorError("string_limit")
            self.check(at + 4, size + 1)
            if self.data[at + 4 + size] != 0:
                raise DescriptorError("unterminated_string")
            raw = bytes(self.data[at + 4:at + 4 + size])
            if b"\0" in raw:
                raise DescriptorError("embedded_string_terminator")
            # Preserve the exact reference bytes; no path/encoding normalization.
            self.raw_strings[at] = raw
        return self.raw_strings[at]


def _string(table, slot: int) -> bytes:
    return table.reader.raw_string(table.pointer(slot, required=True))


def _vector(table, slot: int, width: int, limit: int) -> tuple[int, int]:
    reader = table.reader
    at = table.pointer(slot, required=True)
    count = reader.unpack("I", at)
    if count > limit:
        raise DescriptorError("vector_limit")
    reader.check(at + 4, count * width)
    return count, at + 4


def _untyped(table, known: set[int]) -> int:
    return sum(bool(offset) for slot, offset in enumerate(table.slots) if slot not in known)


def _scene(reader: _Reader, row: dict):
    objects = reader.root.vector(4, MAX_OBJECTS, required=True)
    row.update(object_count=len(objects), uninterpreted_object_count=0, nested_payload_count=0,
               lod_setting_count=0, culling_setting_count=0, finite_value_count=0,
               untyped_object_field_count=0, untyped_setting_field_count=0)
    for at in objects:
        reader.budget.check()
        obj = reader.table(at)
        typ = _string(obj, 0)
        size, start = _vector(obj, 1, 1, MAX_BYTES)
        row["nested_payload_count"] += 1
        row["untyped_object_field_count"] += _untyped(obj, {0, 1})
        if typ not in (LOD_TYPE, CULL_TYPE):
            row["uninterpreted_object_count"] += 1
            continue  # The envelope is bounded; its unknown payload is not interpreted.
        nested = _Reader(reader.data[start:start + size], reader.budget)
        row["untyped_setting_field_count"] += _untyped(nested.root, {2})
        if typ == LOD_TYPE:
            count, values = _vector(nested.root, 2, 4, MAX_LOD_VALUES)
            if not count:
                raise DescriptorError("empty_lod_vector")
            for index in range(count):
                if not math.isfinite(nested.unpack("f", values + 4 * index)):
                    raise DescriptorError("nonfinite_setting")
            row["lod_setting_count"] += 1
        else:
            at = nested.root.field(2, 4, required=True)
            if not math.isfinite(nested.unpack("f", at)):
                raise DescriptorError("nonfinite_setting")
            count = 1
            row["culling_setting_count"] += 1
        row["finite_value_count"] += count
    row["reader_subset_recognized"] = bool(row["lod_setting_count"] + row["culling_setting_count"])


def _model(reader: _Reader, row: dict) -> list[bytes]:
    entries = reader.root.vector(1, MAX_MESHES, required=True)
    refs = []
    row.update(mesh_reference_count=len(entries), lod_reference_count=0,
               untyped_mesh_field_count=0, mesh_reference_checks=0,
               mesh_references_found=0, mesh_references_missing=0,
               mesh_existence_checked=False, all_mesh_references_found=False,
               reader_subset_recognized=bool(entries))
    for at in entries:
        reader.budget.check()
        entry = reader.table(at)
        ref = _string(entry, 0)
        if not ref.endswith(b".trmsh"):
            raise DescriptorError("unsupported_mesh_reference")
        row["lod_reference_count"] += bool(LOD_REFERENCE.search(ref))
        row["untyped_mesh_field_count"] += _untyped(entry, {0})
        refs.append(ref)
    return refs


def inspect(descriptors: list[tuple[str, bytes]] | tuple[tuple[str, bytes], ...], *, mesh_exists=None) -> dict:
    """Inspect 1..4 supplied roots, at most two each of 'trscn' and 'trmdl'.

    All roots validate before optional mesh_exists(index, raw_bytes) calls. It must
    return an exact bool and do only a bounded in-memory existence lookup. Missing
    references are counted, not opened. No predicate means unchecked, not resolved.
    Any malformed input/limit/predicate failure raises DescriptorError without a
    partial report. 'complete' means only that this field walk finished; unknown
    objects/fields remain unproved. Deadline checks cannot interrupt a blocked caller predicate;
    the caller still owns its outer deadline. There is deliberately no file CLI.
    """
    budget = _Budget()
    if type(descriptors) not in (list, tuple):
        raise DescriptorError("root_count_or_shape")
    root_count = len(descriptors)
    if not 1 <= root_count <= MAX_ROOTS:
        raise DescriptorError("root_count_or_shape")
    try:
        # Capture at most four entries, even if a caller mutates its list later.
        descriptors = tuple(descriptors[index] for index in range(root_count))
    except IndexError:
        raise DescriptorError("descriptor_shape_changed") from None
    if mesh_exists is not None and not callable(mesh_exists):
        raise DescriptorError("existence_predicate_required")
    counts, total = {"trscn": 0, "trmdl": 0}, 0
    for item in descriptors:
        budget.check()
        if type(item) is not tuple or len(item) != 2 or type(item[0]) is not str or item[0] not in counts:
            raise DescriptorError("descriptor_kind_or_shape")
        kind, data = item
        if type(data) is not bytes or not 0 < len(data) <= MAX_BYTES:
            raise DescriptorError("decoded_byte_limit_or_type")
        counts[kind] += 1
        total += len(data)
        if counts[kind] > MAX_ROOTS_PER_KIND or total > MAX_TOTAL_BYTES:
            raise DescriptorError("batch_limit")
    rows, references = [], []
    try:
        for index, (kind, data) in enumerate(descriptors):
            reader = _Reader(memoryview(data), budget)
            row = {"scene_settings": kind == "trscn", "model_meshes": kind == "trmdl",
                   "decoded_bytes": len(data), "root_field_count": len(reader.root.slots),
                   "root_present_field_count": sum(bool(offset) for offset in reader.root.slots),
                   "untyped_root_field_count": _untyped(reader.root, {4 if kind == "trscn" else 1})}
            if kind == "trscn":
                _scene(reader, row)
            else:
                references.extend((index, ref) for ref in _model(reader, row))
            rows.append(row)
    except SchemaError:
        raise DescriptorError("invalid_flatbuffer") from None
    if mesh_exists is not None:
        for index, ref in references:
            budget.check()
            try:
                exists = mesh_exists(index, ref)
            except Exception:
                raise DescriptorError("existence_predicate_failed") from None
            budget.check()
            if type(exists) is not bool:
                raise DescriptorError("existence_predicate_result")
            rows[index]["mesh_reference_checks"] += 1
            rows[index]["mesh_references_found" if exists else "mesh_references_missing"] += 1
        for row in rows:
            if row["model_meshes"]:
                row["mesh_existence_checked"] = True
                row["all_mesh_references_found"] = bool(row["mesh_reference_count"]) and not row["mesh_references_missing"]
    budget.check()
    return {"complete": True, "root_count": len(rows), "decoded_bytes": total, "roots": rows,
            "root_provenance_verified": False, "container_verified": False, "format_version_verified": False,
            "full_schema_verified": False, "engine_compatibility_verified": False,
            "scene_compatibility_verified": False, "rig_compatibility_verified": False,
            "material_compatibility_verified": False}
