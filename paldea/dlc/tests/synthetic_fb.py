"""Pure-Python builders for made-up FlatBuffers (.bfbs/.bin), Lua 5.4 (.blua), and AHTB (.tbl) fixtures.

Used exclusively by D0/D1 unit tests so every reader runs end-to-end against real binary
formats with zero game data and zero external DLLs.
"""
from __future__ import annotations

from pathlib import Path
import struct
import sys

PC_WORK = Path(__file__).resolve().parents[2] / ".pc-work"
if str(PC_WORK) not in sys.path:
    sys.path.insert(0, str(PC_WORK))

from W9_flat import BASE, Schema  # noqa: E402
from W9_flat_write import Builder, encode  # noqa: E402

BASE_ID = {name: i for i, name in enumerate(BASE)}


def build_bfbs(objects_spec: list[dict], root_name: str) -> bytes:
    """Build a valid FlatBuffers reflection schema (.bfbs) from a concise Python spec.

    Each item in ``objects_spec`` is ``{"name": str, "fields": [(name, type_spec), ...]}``
    where ``type_spec`` is:
      - scalar/string name (e.g. ``"String"``, ``"Int"``, ``"Float"``, ``"Bool"``)
      - ``("Obj", obj_name)``
      - ``("Vector", elem_name_or_obj_name)``
    """
    obj_index = {o["name"]: i for i, o in enumerate(objects_spec)}
    b = Builder()

    def build_type(tspec) -> int:
        if isinstance(tspec, str):
            return b.table(6, [(0, "b", BASE_ID[tspec]), (2, "i", -1)])
        kind, target = tspec
        if kind == "Obj":
            return b.table(6, [(0, "b", BASE_ID["Obj"]), (2, "i", obj_index[target])])
        if kind == "Vector":
            if target in BASE_ID:
                return b.table(6, [(0, "b", BASE_ID["Vector"]), (1, "b", BASE_ID[target]), (2, "i", -1)])
            return b.table(6, [(0, "b", BASE_ID["Vector"]), (1, "b", BASE_ID["Obj"]), (2, "i", obj_index[target])])
        raise ValueError(f"Unsupported synthetic type spec: {tspec}")

    obj_offsets = []
    for obj in objects_spec:
        field_offsets = []
        for fid, (fname, tspec) in enumerate(obj["fields"]):
            t_off = build_type(tspec)
            n_off = b.string(fname)
            f_off = b.table(7, [
                (0, "offset", n_off),
                (1, "offset", t_off),
                (2, "H", fid),
                (3, "H", 4 + 4 * fid),
            ])
            field_offsets.append(f_off)
        fvec = b.vector_of_offsets(field_offsets)
        oname = b.string(obj["name"])
        obj_offsets.append(b.table(5, [(0, "offset", oname), (1, "offset", fvec)]))

    ovec = b.vector_of_offsets(obj_offsets)
    evec = b.vector_of_offsets([])
    root_off = obj_offsets[obj_index[root_name]]
    schema_table = b.table(5, [
        (0, "offset", ovec),
        (1, "offset", evec),
        (4, "offset", root_off),
    ])
    # FlatBuffers file identifier "BFBS" sits at bytes [4:8]
    b.prep(b.minalign, 8)
    b.head -= 4
    b.buf[b.head : b.head + 4] = b"BFBS"
    b.prepend_uoffset(schema_table)
    return bytes(b.buf[b.head :])


def write_table_fixture(root_dir: Path, rel_bin_path: str, objects_spec: list[dict], root_name: str, value: dict) -> None:
    """Write both ``<rel>.bfbs`` and ``<rel>.bin`` into ``root_dir``."""
    bfbs = build_bfbs(objects_spec, root_name)
    schema = Schema(bfbs)
    binary = encode(schema, value)
    bin_path = root_dir / rel_bin_path
    bfbs_path = root_dir / (rel_bin_path[:-4] + ".bfbs")
    bin_path.parent.mkdir(parents=True, exist_ok=True)
    bfbs_path.write_bytes(bfbs)
    bin_path.write_bytes(binary)


def _varint(n: int) -> bytes:
    out = bytearray()
    parts = [n & 0x7F]
    n >>= 7
    while n:
        parts.append(n & 0x7F)
        n >>= 7
    parts.reverse()
    for i, p in enumerate(parts):
        out.append(p | (0x80 if i == len(parts) - 1 else 0))
    return bytes(out)


def _lua_str(text: str | None) -> bytes:
    if text is None:
        return _varint(0)
    raw = text.encode("utf-8")
    return _varint(len(raw) + 1) + raw


def _lua_proto(consts: list, children: list[bytes]) -> bytes:
    out = bytearray()
    out += _lua_str(None)  # source
    out += _varint(0) + _varint(0)  # line info
    out += bytes([0, 0, 2])  # numparams, is_vararg, maxstacksize
    out += _varint(0)  # ncode
    out += _varint(len(consts))
    for c in consts:
        if c is None:
            out.append(0)
        elif isinstance(c, bool):
            out.append(17 if c else 1)
        elif isinstance(c, int):
            out.append(3)
            out += struct.pack("<q", c)
        elif isinstance(c, float):
            out.append(19)
            out += struct.pack("<d", c)
        elif isinstance(c, str):
            out.append(4)
            out += _lua_str(c)
        else:
            raise TypeError(f"Unsupported Lua constant: {c!r}")
    out += _varint(0)  # upvalues
    out += _varint(len(children))
    for ch in children:
        out += ch
    out += _varint(0) * 4  # debug tables
    return bytes(out)


def build_blua(child_const_lists: list[list]) -> bytes:
    """Build a valid Lua 5.4 bytecode chunk whose root has one child proto per const list."""
    header = (
        b"\x1bLua\x54\x00\x19\x93\r\n\x1a\n"
        + bytes([4, 8, 8])
        + struct.pack("<q", 0x5678)
        + struct.pack("<d", 370.5)
        + bytes([1])
    )
    children = [_lua_proto(cs, []) for cs in child_const_lists]
    return header + _lua_proto(["synthetic_root"], children)


def build_tbl(labels: list[str]) -> bytes:
    """Build a valid AHTB ``.tbl`` buffer containing only label names (zero dialogue text)."""
    out = bytearray(b"AHTB")
    out += struct.pack("<I", len(labels))
    for idx, lbl in enumerate(labels):
        raw = lbl.encode("utf-8") + b"\x00"
        out += struct.pack("<QH", 0x1000 + idx, len(raw)) + raw
    return bytes(out)
