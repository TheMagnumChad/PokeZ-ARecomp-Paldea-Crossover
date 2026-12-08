"""Minimal Lua 5.4 bytecode (.blua) prototype and constant reader.

Used read-only by D0/D1 inspection scripts to extract script function names,
flag literals (FSYS_/FEVT_/WEVT_), trainer/event-battle IDs, item IDs, and
message bank stems from SV/Z-A compiled Lua scripts without executing them.
"""
from __future__ import annotations

from dataclasses import dataclass
import struct


# Lua 5.4 opcodes relevant to discovering function bindings in stripped chunks.
OP_SETTABUP = 15
OP_SETFIELD = 17
OP_CLOSURE = 79


@dataclass
class LuaProto:
    """Decoded constants and child hierarchy of one Lua 5.4 prototype."""

    consts: list
    code: tuple[int, ...]
    children: list["LuaProto"]
    name: str | None = None

    def string_constants(self) -> list[str]:
        return [c for c in self.consts if isinstance(c, str)]

    def all_strings_recursive(self) -> list[str]:
        seen: list[str] = []
        seen_set: set[str] = set()

        def walk(proto: LuaProto) -> None:
            for c in proto.consts:
                if isinstance(c, str) and c not in seen_set:
                    seen_set.add(c)
                    seen.append(c)
            for ch in proto.children:
                walk(ch)

        walk(self)
        return seen


class _Lua54Parser:
    def __init__(self, data: bytes):
        self.d = data
        self.p = 0

    def _u8(self) -> int:
        v = self.d[self.p]
        self.p += 1
        return v

    def _varint(self) -> int:
        x = 0
        while True:
            b = self._u8()
            x = (x << 7) | (b & 0x7F)
            if b & 0x80:
                return x

    def _str(self) -> str | None:
        sz = self._varint()
        if sz == 0:
            return None
        raw = self.d[self.p : self.p + sz - 1]
        self.p += sz - 1
        return raw.decode("utf-8", "replace")

    def _proto(self, int_fmt: str, int_sz: int, num_fmt: str, num_sz: int) -> LuaProto:
        self._str()  # source
        self._varint()  # linedefined
        self._varint()  # lastlinedefined
        self.p += 3  # numparams, is_vararg, maxstacksize
        ncode = self._varint()
        code = struct.unpack_from(f"<{ncode}I", self.d, self.p)
        self.p += ncode * 4

        nk = self._varint()
        consts: list = []
        for _ in range(nk):
            tag = self._u8()
            if tag == 0:
                consts.append(None)
            elif tag == 1:
                consts.append(False)
            elif tag == 17:
                consts.append(True)
            elif tag == 3:
                consts.append(struct.unpack_from(int_fmt, self.d, self.p)[0])
                self.p += int_sz
            elif tag == 19:
                consts.append(struct.unpack_from(num_fmt, self.d, self.p)[0])
                self.p += num_sz
            elif tag in (4, 20):
                consts.append(self._str())
            else:
                raise ValueError(f"Unsupported Lua 5.4 constant tag {tag} at byte {self.p}")

        nup = self._varint()
        self.p += nup * 3

        np = self._varint()
        children = [self._proto(int_fmt, int_sz, num_fmt, num_sz) for _ in range(np)]

        # Skip debug tables (lineinfo, abslineinfo, locvars, upvalues)
        nline = self._varint()
        self.p += nline
        nabs = self._varint()
        for _ in range(nabs):
            self._varint()
            self._varint()
        nloc = self._varint()
        for _ in range(nloc):
            self._str()
            self._varint()
            self._varint()
        nupn = self._varint()
        for _ in range(nupn):
            self._str()

        proto = LuaProto(consts=consts, code=code, children=children)
        _assign_child_names(proto)
        return proto

    def parse(self) -> LuaProto:
        if len(self.d) < 20 or self.d[:5] != b"\x1bLua\x54":
            raise ValueError("Not a Lua 5.4 bytecode chunk")
        self.p = 12  # magic(4) + ver(1) + fmt(1) + LUAC_DATA(6)
        inst_sz = self._u8()
        int_sz = self._u8()
        num_sz = self._u8()
        if inst_sz != 4:
            raise ValueError(f"Unsupported Lua instruction size: {inst_sz}")
        int_fmt = "<q" if int_sz == 8 else "<i"
        num_fmt = "<d" if num_sz == 8 else "<f"
        self.p += int_sz + num_sz + 1  # LUAC_INT + LUAC_NUM + sizeupvalues
        return self._proto(int_fmt, int_sz, num_fmt, num_sz)


def _assign_child_names(proto: LuaProto) -> None:
    """Infer child function names from OP_CLOSURE followed by OP_SETTABUP / OP_SETFIELD."""
    code = proto.code
    consts = proto.consts
    for i, ins in enumerate(code):
        if (ins & 0x7F) != OP_CLOSURE:
            continue
        bx = (ins >> 15) & 0x1FFFF
        if bx >= len(proto.children):
            continue
        # Look ahead 1-2 instructions for SETTABUP / SETFIELD assigning this closure
        for step in (1, 2):
            if i + step >= len(code):
                break
            nxt = code[i + step]
            nop = nxt & 0x7F
            if nop in (OP_SETTABUP, OP_SETFIELD):
                key_idx = (nxt >> 16) & 0xFF
                if key_idx < len(consts) and isinstance(consts[key_idx], str):
                    proto.children[bx].name = consts[key_idx]
                    break


def parse_blua(data: bytes) -> LuaProto:
    """Parse a Lua 5.4 ``.blua`` payload and return the root prototype."""
    return _Lua54Parser(data).parse()


def index_named_protos(root: LuaProto) -> dict[str, LuaProto]:
    """Return a flat ``{qualified_or_local_name: LuaProto}`` index for all named prototypes."""
    out: dict[str, LuaProto] = {}

    def walk(proto: LuaProto, prefix: str) -> None:
        for ch in proto.children:
            if ch.name:
                full = f"{prefix}.{ch.name}" if prefix else ch.name
                out[full] = ch
                walk(ch, full)
            else:
                walk(ch, prefix)

    walk(root, "")
    return out
