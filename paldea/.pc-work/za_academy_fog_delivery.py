"""Check delivery of the three named distant-view or weather fog resources."""

from hashlib import sha256
from io import BytesIO
import json
from time import monotonic

from probe_world_resources import index_romfs, vector
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_academy_point_light_source import BASE, IMAGE, archive_reads, trace
from za_academy_p2_source import interval_evidence
from za_academy_lobby_light import require
from za_native_driver_reference import HASHLIST, HASHLIST_SHA
from za_native_scene_delivery import QA
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import trace_rows
from za_paldea_world_qa import sealed_receipt


PALETTE = 'paldea-launcher-acad-palette-01'
PALETTE_RECEIPT = '178f3334a55479a9a0cb51a126538ffb4162d311bf6721f8ea04b520d682032b'
PALETTE_TRACE = 'bb66863c924fefbb31f16ee640380b62052777b846fa274ae585d58b4da4a8b9'
EFFECTS = {
    'world/ik_obj_template/effect/field/enviroment/distant_view_effect/fog_/fog_0.trsot': 0xb69dea25e710ddb0,
    'ik_effect/data/field/weather/et008/et008fog.ptcl': 0x377375a9a668b491,
    'ik_effect/data/field/weather/et008/et008_fog_wide_range.ptcl': 0xc0280e2ce54234b2,
}
CAP = 2 << 20


def prove():
    names = bounded_bytes(HASHLIST, 16 << 20)
    lines = set(names.splitlines())
    require(sha256(names).hexdigest() == HASHLIST_SHA and all(
        fnv(path) == key and f'0x{key:016X} {path}'.encode('ascii') in lines
        for path, key in EFFECTS.items()), 'The exact local fog resource names changed')
    native = sealed_receipt(PALETTE, PALETTE_RECEIPT)
    raw_trace = bounded_bytes(QA / PALETTE / 'romfs-reads.log', 2 << 20)
    require(native['status'] == 'passed' and native['full_academy_delivery_count'] == 407
            and native['same_complete_save_and_party'] is True and sha256(raw_trace).hexdigest() == PALETTE_TRACE,
            'The verified Academy palette replay changed')
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 14
    owners = archive_members(IMAGE, stamp[0], set(EFFECTS.values()), budget)
    loose = {row['path']: row['size'] for row in index_romfs(IMAGE) if row['path'] in EFFECTS}
    files = {}
    with IMAGE.open('rb') as source:
        archive = Archive(IMAGE, source, budget)
        archive_size = archive.end - archive.start
        covered = {'palette': archive_reads(BytesIO(raw_trace), archive_size), 'baseline': trace(BASE, archive_size)}
        direct = list(trace_rows(BytesIO(raw_trace)))
        for path, key in EFFECTS.items():
            matches = owners[key]
            row = {'archive_owner_count': len(matches), 'loose_romfs_bytes': loose.get(path),
                   'palette_direct_reads': sum(item == path.encode('ascii') and size > 0 for item, _, size, _ in direct)}
            if len(matches) == 1:
                owner, = matches
                start, width = archive.packs[fnv(owner)]
                require(0 < width and 0 <= start <= archive_size - width, 'The exact fog owner lies outside the archive')
                row['owner'] = owner
                row['owner_reads'] = {label: interval_evidence(reads, start, width) for label, reads in covered.items()}
                if width > CAP or not any(result['overlap_read_ordinals'] for result in row['owner_reads'].values()):
                    row['member_check'] = 'owner_exceeds_member_cap' if width > CAP else 'no_read_overlaps_exact_owner'
                    files[path] = row
                    continue
                data, reader, entries = archive.read_pack(owner, maximum_width=width)
                size, offset = vector(reader.table(entries[key]), 4, 1, len(data))
                require(size > 0 and 0 <= offset < offset + size <= width, 'The exact fog member exceeds its owner')
                row['encoded_reads'] = {label: interval_evidence(reads, start + offset, size)
                                        for label, reads in covered.items()}
            files[path] = row
        require(archive.total_read <= len(EFFECTS) * CAP and source_stamp(IMAGE) == stamp,
                'The original source stamp or exact read scope changed')
    return {'kind': 'academy_named_fog_resource_delivery', 'palette_receipt_sha256': PALETTE_RECEIPT,
            'palette_trace_sha256': PALETTE_TRACE, 'files': files, 'rendered_fog_verified': False}


if __name__ == '__main__':
    print(json.dumps(prove(), allow_nan=False), flush=True)
