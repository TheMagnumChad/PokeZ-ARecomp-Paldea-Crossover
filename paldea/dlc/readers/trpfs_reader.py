"""Read-only RomFS + Trinity TRPFD/TRPFS + FlatBuffers reader for SV 4.0.0 and Z-A 2.0.2.

Supports three input modes:
  1. A Switch RomFS image file (``romfs.bin``) containing ``arc/data.trpfd`` and ``arc/data.trpfs``.
  2. An unpacked RomFS directory containing ``arc/data.trpfd`` and ``arc/data.trpfs``.
  3. A loose directory of files (used by synthetic unit tests; no Oodle DLL required).

Oodle decompression uses a local ``ooz.dll`` / ``libooz.so`` built from ``third_party/ooz``
(discovered via ``ooz_path`` argument, ``OOZ_DLL`` env var, or common build paths).
"""
from __future__ import annotations

import ctypes
import os
from pathlib import Path
import struct
import sys

PC_WORK = Path(__file__).resolve().parents[2] / ".pc-work"
if str(PC_WORK) not in sys.path:
    sys.path.insert(0, str(PC_WORK))

from W9_flat import Buf, Schema  # noqa: E402


FNV_OFFSET = 0xCBF29CE484222645
FNV_PRIME = 0x00000100000001B3
MASK64 = 0xFFFFFFFFFFFFFFFF


def fnv1a64(text: str) -> int:
    """Trinity FNV-1a 64-bit hash used by SV and Z-A archive directories."""
    h = FNV_OFFSET
    for b in text.encode("utf-8"):
        h = ((h ^ b) * FNV_PRIME) & MASK64
    return h


def index_romfs(image_path: Path) -> dict[str, tuple[int, int]]:
    """Return ``{logical_path: (file_offset_in_image, byte_size)}`` for a RomFS image."""
    image_path = Path(image_path)
    length = image_path.stat().st_size
    absent = 0xFFFFFFFF
    with image_path.open("rb") as stream:
        header = struct.unpack("<10Q", stream.read(0x50))
        if header[0] != 0x50 or header[9] > length:
            raise ValueError(f"Invalid RomFS header: {image_path}")
        stream.seek(header[3])
        directories = stream.read(header[4])
        stream.seek(header[7])
        files = stream.read(header[8])

    out: dict[str, tuple[int, int]] = {}
    pending = [(0, "")]
    seen_dirs: set[int] = set()
    while pending:
        at, parent = pending.pop()
        if at in seen_dirs:
            continue
        seen_dirs.add(at)
        _, sibling, child, file_at, _, name_len = struct.unpack_from("<6I", directories, at)
        name = directories[at + 24 : at + 24 + name_len].decode("utf-8")
        prefix = parent + name + "/" if name else parent
        if sibling != absent:
            pending.append((sibling, parent))
        if child != absent:
            pending.append((child, prefix))
        while file_at != absent:
            _, next_file, rel_off, size, _, flen = struct.unpack_from("<IIQQII", files, file_at)
            fname = files[file_at + 32 : file_at + 32 + flen].decode("utf-8")
            out[prefix + fname] = (header[9] + rel_off, size)
            file_at = next_file
    return out


class OodleDecoder:
    """Thin ctypes wrapper around ``third_party/ooz`` (``ooz_decompress``)."""

    def __init__(self, dll_path: Path | str | None = None):
        self._path = self._resolve(dll_path)
        self._lib = None

    @staticmethod
    def _resolve(dll_path: Path | str | None) -> Path | None:
        candidates: list[Path] = []
        if dll_path:
            candidates.append(Path(dll_path))
        env = os.environ.get("OOZ_DLL")
        if env:
            candidates.append(Path(env))
        repo_root = Path(__file__).resolve().parents[3]
        for rel in ("ooz.dll", "libooz.so", "libooz.dylib", "tools/za/ooz.dll"):
            candidates.append(repo_root / rel)
        for c in candidates:
            if c.is_file():
                return c
        return None

    def _ensure_loaded(self):
        if self._lib is None:
            if self._path is None:
                raise FileNotFoundError(
                    "Oodle decoder library (ooz.dll/libooz.so) not found. "
                    "Build third_party/ooz or set OOZ_DLL."
                )
            lib = ctypes.CDLL(str(self._path.resolve()))
            lib.ooz_decompress.argtypes = [
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_size_t,
            ]
            lib.ooz_decompress.restype = ctypes.c_int
            self._lib = lib
        return self._lib

    def decompress(self, raw: bytes, expected_size: int) -> bytes:
        lib = self._ensure_loaded()
        out = ctypes.create_string_buffer(expected_size + 64)
        got = lib.ooz_decompress(raw, len(raw), out, expected_size)
        if got != expected_size:
            raise ValueError(f"Oodle decompress failed: expected {expected_size}, got {got}")
        return out.raw[:expected_size]


class TrinityArchive:
    """Read-only accessor for SV 4.0.0 / Z-A 2.0.2 RomFS images or loose fixture folders."""

    def __init__(self, source: Path | str, ooz_path: Path | str | None = None):
        self.source = Path(source)
        self.oodle = OodleDecoder(ooz_path)
        self._is_image = self.source.is_file()
        self._romfs_index: dict[str, tuple[int, int]] | None = None
        self._stream = None
        self._trpfs_base = 0
        self._trpfs_size = 0
        self._file_to_pack: dict[int, int] = {}
        self._pack_names: list[str] = []
        self._pack_spans: dict[int, tuple[int, int]] = {}
        self._pack_cache: dict[str, dict[int, bytes]] = {}
        self._has_trpfs = False
        self._init_index()

    def __enter__(self) -> "TrinityArchive":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        if self._stream is not None:
            self._stream.close()
            self._stream = None

    def _init_index(self) -> None:
        if self._is_image:
            self._romfs_index = index_romfs(self.source)
            self._stream = self.source.open("rb")
            if "arc/data.trpfd" in self._romfs_index and "arc/data.trpfs" in self._romfs_index:
                trpfd = self.read_romfs_file("arc/data.trpfd")
                self._trpfs_base, self._trpfs_size = self._romfs_index["arc/data.trpfs"]
                self._load_trpfd_and_footer(trpfd)
                self._has_trpfs = True
        elif self.source.is_dir():
            trpfd_p = self.source / "arc" / "data.trpfd"
            trpfs_p = self.source / "arc" / "data.trpfs"
            if trpfd_p.is_file() and trpfs_p.is_file():
                self._stream = trpfs_p.open("rb")
                self._trpfs_base = 0
                self._trpfs_size = trpfs_p.stat().st_size
                self._load_trpfd_and_footer(trpfd_p.read_bytes())
                self._has_trpfs = True
        else:
            raise FileNotFoundError(f"Archive source does not exist: {self.source}")

    def _load_trpfd_and_footer(self, trpfd: bytes) -> None:
        b = Buf(trpfd)
        root = b.root()
        v_hashes = b.deref(root.field_at(0))
        n_hashes = b.u("I", v_hashes)
        hashes = struct.unpack_from(f"<{n_hashes}Q", trpfd, v_hashes + 4)

        v_packs = b.deref(root.field_at(1))
        n_packs = b.u("I", v_packs)
        self._pack_names = [b.string(v_packs + 4 + 4 * i) for i in range(n_packs)]

        v_info = b.deref(root.field_at(2))
        n_info = b.u("I", v_info)
        if n_info != n_hashes:
            raise ValueError(f"TRPFD mismatch: {n_hashes} hashes vs {n_info} file_info entries")

        file_to_pack: dict[int, int] = {}
        for i, h in enumerate(hashes):
            fi = b.table(b.deref(v_info + 4 + 4 * i))
            slot0 = fi.field_at(0)
            file_to_pack[h] = b.u("Q", slot0) if slot0 is not None else 0
        self._file_to_pack = file_to_pack

        # Parse ONEPACK footer of data.trpfs
        self._stream.seek(self._trpfs_base)
        magic, footer_off = struct.unpack("<8sQ", self._stream.read(16))
        if magic != b"ONEPACK\0":
            raise ValueError(f"Invalid ONEPACK magic: {magic!r}")
        self._stream.seek(self._trpfs_base + footer_off)
        footer_bytes = self._stream.read(self._trpfs_size - footer_off)
        fb = Buf(footer_bytes)
        fr = fb.root()
        vh = fb.deref(fr.field_at(0))
        nh = fb.u("I", vh)
        ph = struct.unpack_from(f"<{nh}Q", footer_bytes, vh + 4)
        vo = fb.deref(fr.field_at(1))
        no = fb.u("I", vo)
        po = struct.unpack_from(f"<{no}Q", footer_bytes, vo + 4)
        ordered = sorted(po)
        ends = dict(zip(ordered, ordered[1:] + [footer_off]))
        self._pack_spans = {h: (off, ends[off] - off) for h, off in zip(ph, po)}

    def list_romfs_files(self) -> list[str]:
        if self._is_image and self._romfs_index is not None:
            return sorted(self._romfs_index)
        return sorted(
            p.relative_to(self.source).as_posix()
            for p in self.source.rglob("*")
            if p.is_file()
        )

    def read_romfs_file(self, rel_path: str) -> bytes | None:
        rel_path = rel_path.lstrip("/")
        if self._is_image and self._romfs_index is not None:
            span = self._romfs_index.get(rel_path)
            if span is None:
                return None
            self._stream.seek(span[0])
            return self._stream.read(span[1])
        p = self.source / rel_path
        return p.read_bytes() if p.is_file() else None

    def list_packs(self, substr: str | None = None) -> list[str]:
        if substr is None:
            return list(self._pack_names)
        needle = substr.lower()
        return [p for p in self._pack_names if needle in p.lower()]

    def pack_for_file(self, path: str) -> str | None:
        pidx = self._file_to_pack.get(fnv1a64(path))
        if pidx is None:
            return None
        return self._pack_names[pidx]

    def has_file(self, path: str) -> bool:
        if not self._is_image and (self.source / path).is_file():
            return True
        if self._has_trpfs and fnv1a64(path) in self._file_to_pack:
            return True
        return self._is_image and self._romfs_index is not None and path in self._romfs_index

    def read_pack_members(self, pack_name: str) -> dict[int, bytes]:
        if pack_name in self._pack_cache:
            return self._pack_cache[pack_name]
        span = self._pack_spans.get(fnv1a64(pack_name))
        if span is None:
            raise KeyError(f"Pack not found in data.trpfs: {pack_name}")
        off, size = span
        self._stream.seek(self._trpfs_base + off)
        raw_pack = self._stream.read(size)
        b = Buf(raw_pack)
        root = b.root()
        vh = b.deref(root.field_at(0))
        nh = b.u("I", vh)
        keys = struct.unpack_from(f"<{nh}Q", raw_pack, vh + 4)
        vf = b.deref(root.field_at(1))
        nf = b.u("I", vf)
        out: dict[int, bytes] = {}
        for i in range(nf):
            ft = b.table(b.deref(vf + 4 + 4 * i))
            comp_at = ft.field_at(1)
            comp = raw_pack[comp_at] if comp_at is not None else 0xFF
            size_at = ft.field_at(3)
            uncomp_size = b.u("Q", size_at) if size_at is not None else 0
            data_at = ft.field_at(4)
            if data_at is None:
                out[keys[i]] = b""
                continue
            vd = b.deref(data_at)
            dn = b.u("I", vd)
            payload = raw_pack[vd + 4 : vd + 4 + dn]
            if comp == 0xFF or uncomp_size == dn:
                out[keys[i]] = payload
            else:
                out[keys[i]] = self.oodle.decompress(payload, uncomp_size)
        if len(self._pack_cache) > 64:
            self._pack_cache.clear()
        self._pack_cache[pack_name] = out
        return out

    def read_file(self, path: str) -> bytes | None:
        """Read a logical game path (loose directory first, then TRPFS, then raw RomFS)."""
        norm = path.lstrip("/")
        if not self._is_image:
            loose = self.source / norm
            if loose.is_file():
                return loose.read_bytes()
        if self._has_trpfs:
            h = fnv1a64(norm)
            pidx = self._file_to_pack.get(h)
            if pidx is not None:
                members = self.read_pack_members(self._pack_names[pidx])
                return members.get(h)
        return self.read_romfs_file(norm)

    def read_required(self, path: str) -> bytes:
        data = self.read_file(path)
        if data is None:
            raise FileNotFoundError(f"Logical path not found in archive: {path}")
        return data

    def read_table(
        self,
        bin_path: str,
        bfbs_path: str | None = None,
        *,
        enum_names: bool = True,
    ) -> dict:
        """Decode a FlatBuffers ``.bin`` table using its sibling ``.bfbs`` reflection schema."""
        schema_path = bfbs_path or (
            bin_path[:-4] + ".bfbs" if bin_path.endswith(".bin") else bin_path + ".bfbs"
        )
        schema = Schema(self.read_required(schema_path))
        return schema.decode(self.read_required(bin_path), enum_names=enum_names)


def read_tbl_labels(tbl_bytes: bytes) -> list[str]:
    """Return ordered message label names from an AHTB ``.tbl`` file (no dialogue text)."""
    if len(tbl_bytes) < 8 or tbl_bytes[:4] != b"AHTB":
        raise ValueError("Not an AHTB .tbl buffer")
    count = struct.unpack_from("<I", tbl_bytes, 4)[0]
    labels: list[str] = []
    pos = 8
    for _ in range(count):
        _hash, name_len = struct.unpack_from("<QH", tbl_bytes, pos)
        pos += 10
        raw = tbl_bytes[pos : pos + name_len]
        labels.append(raw.rstrip(b"\x00").decode("utf-8", "replace"))
        pos += name_len
    return labels
