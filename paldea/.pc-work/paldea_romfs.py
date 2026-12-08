"""List file names and byte ranges in an unpacked RomFS image."""
from pathlib import Path
import struct


def index_romfs(path):
    path = Path(path)
    length = path.stat().st_size
    absent = 0xffffffff
    with path.open("rb") as stream:
        def table(offset, size):
            if offset + size > length:
                raise ValueError("RomFS region exceeds image")
            stream.seek(offset)
            data = stream.read(size)
            if len(data) != size:
                raise ValueError("Short RomFS read")
            return data

        header = struct.unpack("<10Q", table(0, 80))
        if header[0] != 80 or header[9] > length:
            raise ValueError("Invalid RomFS header")
        for offset, size in zip(header[1:9:2], header[2:9:2]):
            if offset + size > length:
                raise ValueError("Invalid RomFS metadata range")
        directories = table(header[3], header[4])
        files = table(header[7], header[8])

    def entry_name(data, at, size):
        if at + size > len(data):
            raise ValueError("Invalid RomFS name length")
        name = data[at:at + size].decode("utf-8")
        if name in (".", "..") or any(c in name for c in "/\\:\0"):
            raise ValueError("Unsafe RomFS name")
        return name

    seen_dirs, seen_files, seen_paths = set(), set(), set()
    pending = [(0, "")]
    rows = []
    while pending:
        at, parent = pending.pop()
        if at in seen_dirs or at + 24 > len(directories):
            raise ValueError("Invalid or repeated RomFS directory")
        seen_dirs.add(at)
        _, sibling, child, file_at, _, size = struct.unpack_from("<6I", directories, at)
        name = entry_name(directories, at + 24, size)
        if not name and at != 0:
            raise ValueError("Empty RomFS directory name")
        prefix = parent + name + "/" if name else parent
        if sibling != absent:
            pending.append((sibling, parent))
        if child != absent:
            pending.append((child, prefix))
        while file_at != absent:
            if file_at in seen_files or file_at + 32 > len(files):
                raise ValueError("Invalid or repeated RomFS file")
            seen_files.add(file_at)
            _, next_file, relative, size, _, n = struct.unpack_from("<IIQQII", files, file_at)
            name = entry_name(files, file_at + 32, n)
            logical = prefix + name
            offset = header[9] + relative
            if not name or logical in seen_paths or offset + size > length:
                raise ValueError("Invalid RomFS file range or name")
            seen_paths.add(logical)
            rows.append(dict(path=logical, offset=offset, size=size))
            file_at = next_file
    return sorted(rows, key=lambda row: row["path"])
