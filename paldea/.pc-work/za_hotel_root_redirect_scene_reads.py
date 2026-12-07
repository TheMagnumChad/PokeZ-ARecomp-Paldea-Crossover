"""Compare only the two stock floors' scene, navmesh and influence owners."""

import json
from time import monotonic

from build_za_hotel_host_clock import digest, require
from story_avatar_uniform_trace import pinned
from verify_violet_academy_walk_runtime import completed_run
from violet_scene_dependencies import Archive, _Budget, fnv
from violet_scene_stage import source_stamp
from za_hotel_2f_dispatch_clock import CAPTURES
from za_hotel_root_redirect import RUN, readback
from za_native_hotel_elevator_2f_scene import OWNER, REPORT, REPORT_SHA, admission
from za_native_hotel_elevator_floor_trace import PINS_PATH, SECOND, checked_outcome_pins
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import HOTEL_PACK, QA
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import INPUT


REDIRECT_SHA = '98574d93799225cc65952d181c6c1a2f16ca71a82db6bc122b36ab54349883a9'
REDIRECT_TRACE_SHA = 'ac12d3bd6ba0288a9b4454cc3174a5ad1db9bcae53a19e2537dfa41ec289dc32'
LOBBY = 'hotel-root-key-handoff-01'
LOBBY_SHA = 'c447aae424c856f822c77b81860e4d937b10c89cc64977463d11a68a484f7c39'


def archived_trace(run, digest_pin=None):
    path = QA / run / 'romfs-reads.log'
    if digest_pin:
        require(digest(path) == digest_pin, 'The sealed original archive trace changed')
    return bounded_bytes(path, 4 << 20).decode('ascii').splitlines()


def counts_for(rows, extent, transition):
    if extent is None:
        return {'key_in_archive': False}
    prefix = f'arc/data.trpfs {extent[0]:x} {extent[1]:x} '
    exact = [index for index, row in enumerate(rows, 1) if row.startswith(prefix)]
    return {'key_in_archive': True, 'before_root_read': [index for index in exact if index < transition],
            'from_root_read': [index for index in exact if index >= transition]}


def main():
    completed_run(QA / RUN, f'paldea-unified-za-{RUN}', CAPTURES)
    completed_run(QA / LOBBY, f'paldea-unified-za-{LOBBY}', CAPTURES)
    redirected = pinned(QA / RUN / 'receipt.json', REDIRECT_SHA)['hotel_2f_storage_request']
    target = archived_trace(RUN, REDIRECT_TRACE_SHA)
    log = bounded_bytes(QA / RUN / 'game.log', 16 << 20).decode('utf-8', errors='replace').lower()
    require(readback(log, target) == redirected and redirected['handoff_arguments_consumed'] is True
            and redirected['alternate_2f_owner']['after_redirect'] == [1044], 'Expected the witnessed alternate root handoff')
    lobby = pinned(QA / LOBBY / 'receipt.json', LOBBY_SHA)['hotel_2f_storage_request']
    require(lobby['clock']['trace_ordinal'] == 1044, 'Expected the matched native lobby control')
    admission()
    groups = released_report(REPORT, REPORT_SHA)['whole_owner_differences_from_held_menu'][SECOND]
    _, receipt_hash, trace_hash, width, _ = checked_outcome_pins(bounded_bytes(PINS_PATH, 8192))[SECOND]
    pinned(QA / SECOND / 'receipt.json', receipt_hash)
    second = archived_trace(SECOND, trace_hash)
    require(len(second) == width, 'The archived second-floor control changed')

    owners = {'lobby_scene': HOTEL_PACK, 'lobby_navmesh': 'arc/fieldnavmeshnavmesht1_i001_navmesh.trnm.trpak',
              'lobby_influence': 'arc/ai_influencet1_i001_00_00.imap.trpak', 'second_scene': OWNER,
              'second_navmesh': groups['navmesh']['first'][0]['owner'], 'second_influence': groups['influence_map']['first'][0]['owner']}
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 10
    controls = [('original_1f', archived_trace(LOBBY), 1044), ('native_2f', second, 1105), ('redirected_1f', target, 1044)]
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        findings = {name: {role: counts_for(rows, archive.packs.get(fnv(owner)), root)
                           for role, owner in owners.items()} for name, rows, root in controls}
        require(archive.total_read == 0, 'The read comparison should only inspect catalogue metadata')
    require(source_stamp(image) == stamp, 'The original staged archive changed')
    print(json.dumps({'redirect_receipt_sha256': REDIRECT_SHA, 'comparisons': findings, 'availability_or_cache_lifetime_verified': False,
                      'typed_area_registration_verified': False, 'archive_payloads_opened': 0}), flush=True)


if __name__ == '__main__':
    main()
