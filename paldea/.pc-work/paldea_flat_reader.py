"""Bounded FlatBuffer primitives from project revision 15fd201."""
from __future__ import annotations

import hashlib
import struct
from typing import Any


MAX_BYTES = 4 * 1024 * 1024
MAX_OBJECTS = 4096
MAX_ENUMS = 4096
MAX_FIELDS = 65536
MAX_FIELDS_PER_OBJECT = 4096
MAX_ENUM_VALUES = 131072
MAX_VECTOR_ITEMS = 262144
MAX_STRING_BYTES = 4096
MAX_REPORT_BYTES = 1024 * 1024
MAX_DIFF_ITEMS = 64
BASE_TYPES = ("None", "UType", "Bool", "Byte", "UByte", "Short", "UShort", "Int", "UInt",
              "Long", "ULong", "Float", "Double", "String", "Vector", "Obj", "Union", "Array", "Vector64")


class SchemaError(ValueError):
    """Sanitized input diagnostic, without names, paths, or buffer contents."""
    pass


def name_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class Reader:
    def __init__(self, data: bytes):
        if len(data) > MAX_BYTES:
            raise SchemaError("schema_byte_limit")
        self.data = data
        self.tables: dict[int, Table] = {}
        self.strings: dict[int, str] = {}
        self.vector_items = 0
        self.metadata_tables: set[int] = set()
        if len(data) < 8 or data[4:8] != b"BFBS":
            raise SchemaError("missing_BFBS_identifier")
        root = self.unpack("I", 0)
        if root < 8 or root % 4:
            raise SchemaError("invalid_schema_root_offset")
        self.root = self.table(root)

    def check(self, at: int, width: int):
        if at < 0 or width < 0 or at > len(self.data) - width:
            raise SchemaError("buffer_bounds")

    def unpack(self, fmt: str, at: int):
        width = struct.calcsize("<" + fmt)
        self.check(at, width)
        if at % width:
            raise SchemaError("scalar_alignment")
        return struct.unpack_from("<" + fmt, self.data, at)[0]

    def indirect(self, at: int) -> int:
        offset = self.unpack("I", at)
        if offset == 0 or (at + offset) % 4:
            raise SchemaError("invalid_relative_offset")
        self.check(at + offset, 4)
        return at + offset

    def table(self, at: int) -> "Table":
        if at not in self.tables:
            if len(self.tables) >= MAX_VECTOR_ITEMS:
                raise SchemaError("reflection_table_limit")
            self.tables[at] = Table(self, at)
        return self.tables[at]

    def string(self, at: int) -> str:
        if at not in self.strings:
            size = self.unpack("I", at)
            if size > MAX_STRING_BYTES:
                raise SchemaError("string_byte_limit")
            self.check(at + 4, size + 1)
            if self.data[at + 4 + size] != 0:
                raise SchemaError("unterminated_string")
            try:
                self.strings[at] = self.data[at + 4:at + 4 + size].decode("utf-8")
            except UnicodeDecodeError:
                raise SchemaError("invalid_utf8_string") from None
        return self.strings[at]


class Table:
    def __init__(self, reader: Reader, at: int):
        self.reader, self.at = reader, at
        if at % 4:
            raise SchemaError("table_alignment")
        vtable = at - reader.unpack("i", at)
        size, self.byte_size = reader.unpack("H", vtable), reader.unpack("H", vtable + 2)
        if size < 4 or size % 2 or size > 132 or self.byte_size < 4:
            raise SchemaError("invalid_vtable")
        reader.check(vtable, size)
        reader.check(at, self.byte_size)
        self.slots = [reader.unpack("H", vtable + offset) for offset in range(4, size, 2)]
        nonzero = [offset for offset in self.slots if offset]
        if len(set(nonzero)) != len(nonzero) or any(offset < 4 or offset >= self.byte_size for offset in nonzero):
            raise SchemaError("invalid_field_offset")

    def field(self, slot: int, width: int = 4, required: bool = False) -> int | None:
        offset = self.slots[slot] if slot < len(self.slots) else 0
        if not offset:
            if required:
                raise SchemaError("required_reflection_field_missing")
            return None
        if offset + width > self.byte_size:
            raise SchemaError("field_exceeds_table")
        self.reader.check(self.at + offset, width)
        return self.at + offset

    def scalar(self, slot: int, fmt: str, default=0):
        at = self.field(slot, struct.calcsize("<" + fmt))
        return self.reader.unpack(fmt, at) if at is not None else default

    def boolean(self, slot: int) -> bool:
        value = self.scalar(slot, "B")
        if value not in (0, 1):
            raise SchemaError("invalid_boolean")
        return bool(value)

    def pointer(self, slot: int, required: bool = False) -> int | None:
        at = self.field(slot, required=required)
        return self.reader.indirect(at) if at is not None else None

    def child(self, slot: int, required: bool = False) -> "Table | None":
        at = self.pointer(slot, required)
        return self.reader.table(at) if at is not None else None

    def string(self, slot: int, required: bool = False) -> str | None:
        at = self.pointer(slot, required)
        return self.reader.string(at) if at is not None else None

    def name(self, slot: int = 0) -> str:
        value = self.string(slot, required=True)
        if not value or "\0" in value:
            raise SchemaError("invalid_reflection_name")
        return value

    def vector(self, slot: int, limit: int, required: bool = False) -> list[int]:
        at = self.pointer(slot, required)
        if at is None:
            return []
        count = self.reader.unpack("I", at)
        if count > limit or self.reader.vector_items + count > MAX_VECTOR_ITEMS:
            raise SchemaError("vector_item_limit")
        self.reader.check(at + 4, count * 4)
        self.reader.vector_items += count
        return [self.reader.indirect(at + 4 + 4 * index) for index in range(count)]

    def extras(self, attributes: int | None = None, docs: int | None = None, file: int | None = None):
        if self.at in self.reader.metadata_tables:
            return
        self.reader.metadata_tables.add(self.at)
        if attributes is not None:
            for at in self.vector(attributes, 4096):
                item = self.reader.table(at)
                item.string(0, required=True)
                item.string(1)
        if docs is not None:
            for at in self.vector(docs, 4096):
                self.reader.string(at)
        if file is not None:
            self.string(file)
