"""Stage a private stock-host image with a checked Hotel pack and catalogue."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copy2, disk_usage
import struct
from tempfile import TemporaryDirectory
from time import monotonic

from story_avatar_stock_lwb_pack_growth import shift_archive_offsets
from story_avatar_stock_lwb_pack_growth_stage import blocks, emit, stamp
from story_avatar_uniform_trace import bounded
from violet_scene_dependencies import Archive, _Budget, fnv, index_romfs, span
from violet_scene_onepack_stage import cached_writers
from za_hotel_catalogue_alias import SOURCE, KEYS, build_catalogue, hotel_rows, layout, read_catalogue
from za_native_hotel_door_points import PACK_SIZE
from za_native_hotel_pack_alias import build_hotel_pack
from za_native_named_hotel_child import CHILD_RECEIPT, CHILD_SEED, CHILD_SHA, STOCK_CHILD, source_member
from za_native_scene_delivery import HOTEL_PACK, fnv_words, ingredient
from za_native_station_blua_event_stage import FOOTER_SHA
from za_native_station_blua_pack_preflight import (
    ARCHIVE_BYTES, DIRECTORY_PATH, FOOTER_AT, FOOTER_BYTES, ROMFS_BYTES,
)
from za_native_trace_packs import PACK_ARCHIVE


START = 0xe8b2c080
STOCK = 'hotel-packed-stock-01'
NAMED = 'hotel-packed-named-01'
EXEFS = ('main', 'main.npdm', 'rtld', 'sdk')


def entries(image):
    return {row['path']: (row['offset'], row['size']) for row in index_romfs(image)}


def metadata_fields(stream, paths, limit):
    h = struct.unpack('<10Q', span(stream, 0, 80, 0, limit))
    at, width, data_base = h[7:10]
    if h[0] != 80 or not 0 < width <= 32 << 20 or not 0 <= data_base < limit:
        raise ValueError('Expected bounded direct RomFS file metadata')
    metadata = span(stream, at, width, 0, limit)
    expected = {(name.rsplit('/', 1)[-1].encode('utf-8'), bounds): name for name, bounds in paths.items()}
    if len(expected) != len(paths):
        raise ValueError('A known RomFS file metadata row is ambiguous')
    found = {}
    offset = 0
    while offset < width:
        if not offset + 32 <= width:
            raise ValueError('The RomFS file metadata has a short entry')
        _, _, relative, size, _, length = struct.unpack_from('<IIQQII', metadata, offset)
        end = offset + 32 + length
        if not 0 < length <= 1024 or end > width:
            raise ValueError('The RomFS file metadata has an invalid name extent')
        name = metadata[offset + 32:end]
        path = expected.get((name, (data_base + relative, size)))
        if path is not None:
            if path in found:
                raise ValueError('A known RomFS file metadata row is ambiguous')
            found[path] = at + offset + 8
        offset = (end + 3) & ~3
    if offset != width or found.keys() != paths.keys():
        raise ValueError('The exact RomFS file rows did not resolve')
    return data_base, found


def prepare(named):
    budget = _Budget()
    budget.deadline = monotonic() + 22
    original = read_catalogue(SOURCE)
    _, _, declared = hotel_rows(*layout(original, budget), KEYS[:2])
    paths = entries(SOURCE)
    archive_at, width = paths[PACK_ARCHIVE]
    if width != ARCHIVE_BYTES:
        raise ValueError('The source archive size changed')
    child = source_member(CHILD_SEED, CHILD_RECEIPT, STOCK_CHILD, CHILD_SHA, 3424)
    with SOURCE.open('rb') as stream:
        index = Archive(SOURCE, stream, budget)
        if index.packs.get(fnv(HOTEL_PACK)) != (START, PACK_SIZE):
            raise ValueError('The exact native room pack interval changed')
        stock, _, _ = index.read_pack(HOTEL_PACK, maximum_width=PACK_SIZE)
        header = span(stream, archive_at, 16, archive_at, archive_at + width)
        footer = span(stream, archive_at + FOOTER_AT, FOOTER_BYTES, archive_at, archive_at + width)
        if sha256(footer).hexdigest() != FOOTER_SHA:
            raise ValueError('The original archive footer digest changed')
        layout_proof = metadata_fields(stream, paths, ROMFS_BYTES)
    pack, proof = build_hotel_pack(stock, declared, child, budget, unpack=index.decoder.unpack,
                                   encode=cached_writers()['oodle_stored'], named=named)
    growth = proof['new_pack_growth_bytes']
    moved_header, moved_footer = shift_archive_offsets(header, footer, budget, key=fnv(HOTEL_PACK), start=START,
                                                       width=PACK_SIZE, growth=growth)
    catalogue, details = build_catalogue(original, budget, declared=proof['new_declared_pack_bytes'], named=named)
    report = {'pack': proof, 'catalogue': details | {'bytes': len(catalogue), 'sha256': sha256(catalogue).hexdigest()},
              'private_source_file_rows': len(paths), 'room_pack_fnv_words': fnv_words(pack)}
    return paths, layout_proof, moved_header, pack, moved_footer, catalogue, report


def align16(stream):
    at = stream.tell()
    stream.write(bytes(-at % 16))
    return stream.tell()


def relocate(at, width, start, end, growth):
    if at >= end:
        return at + growth
    if at + width <= start:
        return at
    raise ValueError('An unrelated RomFS interval overlaps the archive')


def stage(named, proof_only):
    start_stamp = stamp(SOURCE.stat())
    paths, (data_base, fields), header, pack, footer, catalogue, report = prepare(named)
    if proof_only:
        if stamp(SOURCE.stat()) != start_stamp:
            raise ValueError('The original staged image changed')
        return report

    root = ingredient(NAMED if named else STOCK)
    growth = len(pack) - PACK_SIZE
    if root.exists() or disk_usage(root.parent).free < ROMFS_BYTES + growth + len(catalogue) + (64 << 20):
        raise ValueError('The sealed new staging folder or free extent is unavailable')
    deadline = monotonic() + 160
    stock_at, _ = paths[PACK_ARCHIVE]
    stock_end = stock_at + ARCHIVE_BYTES
    stock_span = START + PACK_SIZE
    if not data_base <= stock_at < stock_end <= ROMFS_BYTES:
        raise ValueError('The original archive is outside the exact RomFS data span')
    with TemporaryDirectory(dir=root.parent, prefix=f'.{root.name}-') as private_dir:
        temporary = Path(private_dir)
        if temporary.parent != root.parent or temporary.resolve(strict=True) != temporary:
            raise ValueError('Expected a directly owned private staging directory')
        image = temporary / 'romfs.bin'
        with SOURCE.open('rb') as source, image.open('xb') as out:
            original_header = struct.unpack('<10Q', span(source, 0, 80, 0, ROMFS_BYTES))
            moved_tables = {i: relocate(original_header[i], original_header[i + 1], stock_at, stock_end, growth)
                            for i in (1, 3, 5, 7)}
            for block in blocks(source, 0, stock_at, deadline):
                if out.write(block) != len(block):
                    raise OSError('Short copy of the private stock image')
            archive_hash = sha256()
            emit(out, header, archive_hash)
            for block in blocks(source, stock_at + 16, START - 16, deadline):
                emit(out, block, archive_hash)
            emit(out, pack, archive_hash)
            for block in blocks(source, stock_at + stock_span, FOOTER_AT - stock_span, deadline):
                emit(out, block, archive_hash)
            emit(out, footer, archive_hash)
            archive_size = out.tell() - stock_at
            if archive_size != ARCHIVE_BYTES + growth:
                raise ValueError('The rewritten archive does not have the proven size')
            for block in blocks(source, stock_end, ROMFS_BYTES - stock_end, deadline):
                if out.write(block) != len(block):
                    raise OSError('Short copy of the RomFS ranges after the archive')
            if out.tell() != ROMFS_BYTES + growth:
                raise ValueError('The copied stock extents did not retain the proven lengths')
            catalogue_at = align16(out)
            if out.write(catalogue) != len(catalogue):
                raise OSError('Short write of the checked private catalogue')
            total = out.tell()
            changed = {DIRECTORY_PATH: (catalogue_at, len(catalogue)), PACK_ARCHIVE: (stock_at, archive_size)}
            expected = {name: (relocate(offset, size, stock_at, stock_end, growth), size)
                        for name, (offset, size) in paths.items() if name not in changed}
            expected.update(changed)
            for index, offset in moved_tables.items():
                out.seek(8 * index)
                if out.write(struct.pack('<Q', offset)) != 8:
                    raise OSError('Short write of a RomFS header offset')
            for name, (offset, size) in expected.items():
                out.seek(relocate(fields[name], 16, stock_at, stock_end, growth))
                if out.write(struct.pack('<QQ', offset - data_base, size)) != 16:
                    raise OSError('Short write of a sealed RomFS file entry')
            if stamp(SOURCE.stat()) != start_stamp:
                raise ValueError('The staged stock source changed during image copy')
        if entries(image) != expected or image.stat().st_size != total:
            raise ValueError('The image did not retain all unrelated path mappings')
        with image.open('rb') as stream:
            if (span(stream, catalogue_at, len(catalogue), 0, total) != catalogue
                    or span(stream, stock_at, 16, 0, total) != header
                    or span(stream, stock_at + START, len(pack), 0, total) != pack
                    or span(stream, stock_at + FOOTER_AT + growth, len(footer), 0, total) != footer):
                raise ValueError('Private image member readback differs')
        (temporary / 'exefs').mkdir()
        for name in EXEFS:
            source = SOURCE.parent / 'exefs' / name
            if source.resolve(strict=True) != source or not 0 < source.stat().st_size <= 40 << 20:
                raise ValueError('Expected only the known local exefs inputs')
            copy2(source, temporary / 'exefs' / name)
        report.update(kind='za_private_packed_hotel_image', image_bytes=total, image_mtime_ns=image.stat().st_mtime_ns,
                      archive_stream_sha256=archive_hash.hexdigest(),
                      resolved_files=changed, original_source_unchanged=True, same_host_required=True)
        with (temporary / 'receipt.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2)
            stream.write('\n')
        temporary.rename(root)
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--named', action='store_true')
    parser.add_argument('--proof-only', action='store_true')
    args = parser.parse_args()
    report = stage(args.named, args.proof_only)
    print(json.dumps(report | {'image_staged': not args.proof_only, 'native_activation_verified': False}), flush=True)


if __name__ == '__main__':
    main()
