"""Stage the exact private appended Poco destination pair under the ordinary slot."""

from argparse import ArgumentParser
import json

import za_poco_gare_arrival as arrival
import za_poco_map_draw_qa as draw
import za_poco_private_destination as destination


PRIVATE = draw.replay.PRIVATE
OUT = PRIVATE / 'za-poco-private-destination-fixture-01'
OUTPUT_FILES = {destination.jump.PATH: 'jump_points.bin', destination.building.MAP_BUILDING: 'map_buildings.bin'}


def admitted_remap():
    earlier = arrival.admitted_arrival()
    arrival.admitted_continue()
    source = earlier['poco_native_travel']['jump_table_delivery']
    size, digest = destination.RELEASED_REMAP
    draw.require(arrival.ARRIVAL_RECEIPT_SHA == destination.ARRIVAL_RECEIPT
                 and (source['expected_bytes'], source['mounted_sha256'], source['complete_native_read_range'])
                 == (size, digest, True), 'The sealed signed Poco landing no longer admits the prior remap.')
    retained = draw.pinned(arrival.QA / arrival.RUN / 'data' / destination.jump.FILE, size, digest)
    draw.require(len(retained) == size, 'The exact delivered Poco remap span changed.')
    return retained


def stage():
    remap = admitted_remap()
    draw.require(OUT.parent.resolve(strict=True) == PRIVATE and OUT.resolve() == OUT and not OUT.exists(),
                 'Expected only the fresh named private Poco travel fixture directory.')
    stock_jump, reflection = destination.jump.original()
    building = destination.building
    admitted_buildings = []
    catalogued = building.inspect_registry_candidates({building.MAP_BUILDING: building.MAP_BUILDING_KEY},
                                                      consume_building=admitted_buildings.append)
    draw.require(len(catalogued['candidates']) == len(admitted_buildings) == 1
                 and catalogued['candidates'][0]['owner_count'] == 1,
                 'The exact original map buildings no longer resolve to one readable owner.')
    files, proof = destination.prepare(stock_jump, reflection, admitted_buildings[0], remap)
    draw.require(files.keys() == OUTPUT_FILES.keys() and proof['native_selection_or_travel_verified'] is False,
                 'The private two-table Poco fixture escaped its staging scope.')
    OUT.mkdir()
    for name, file in OUTPUT_FILES.items():
        path = OUT / file
        with path.open('xb') as stream:
            stream.write(files[name])
        item = proof['files'][name]
        draw.require(len(draw.pinned(path, item['bytes'], item['sha256'])) == item['bytes'],
                     'The private staged table failed exact readback.')
        item['relative_to_private'] = path.relative_to(PRIVATE).as_posix()
    return proof | {'destination_fixture_staged': True, 'original_inputs_written': False, 'raw_payload_output_bytes': 0}


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-admission', action='store_true')
    mode.add_argument('--stage', action='store_true')
    if cli.parse_args().dry_admission:
        admitted_remap()
        print('Signed native Poco arrival, Continue and prior delivered landing table checked.')
    else:
        print(json.dumps(stage(), allow_nan=False), flush=True)
