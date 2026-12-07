"""Read back both door references and decode the selected Violet collision meshes."""
import EH_academy_rooms as eh
from DU_interiors import ce, scene
from W4C_ground_models import scene_col_refs
from W4_collider_convert import legacy_triangles
from W4Z_area_zero import surface_y
from W4_streaming_tree import ZA, resolve, _Budget


def check():
    routes = eh.pairs()
    path = f'{ce.AREA}/{ce.DOOR}'
    donor = resolve(ZA, [path], _Budget())[path]
    assert ce.digest(donor) == ce.DOOR_SHA
    doors = ce.record_doors(routes, scene.parse(donor)['objects'][0], prefix='eh_door')
    index = {r['key']: r for group in doors.values() for r in group}
    for r in index.values():
        peer = index[r['peer']]
        glue = ce.door_blob(r['object'], 'trinity_GluePlugin')['payload']
        assert [scene._str(glue, scene._ref(glue, ptr)) for ptr in ce.door_link_fields(glue)] == [peer['key'], peer['area']]
        assert peer['peer'] == r['key']
    manifest = ce.read_json(ce.LEGACY_BASE / 'manifest.json')
    for end in ce.source_routes()[0]['academy']:
        record, = [r for r in manifest['doors'][end['area']] if r['route'] == 'academy']
        assert all(record[k] == v for k,v in end.items())
        leaf = ce.MOD + ce.leaf_path(end['area'])
        overlay = eh.dy.STAGE / leaf
        data = (overlay if overlay.exists() else ce.LEGACY_BASE / leaf).read_bytes()
        obj, = [o for o in scene.parse(data)['objects'] if ce.objects.name(o) == record['key']]
        glue = ce.door_blob(obj, 'trinity_GluePlugin')['payload']
        assert [scene._str(glue, scene._ref(glue,p)) for p in ce.door_link_fields(glue)] == [record['peer'],record['destination']]
    endpoints = [e for pair in routes.values() for e in pair] + [ce.source_routes()[0]["academy"][1]]
    for room, area in eh.rooms().items():
        triangles = eh.du.geometry(room)[3]
        for end in (e for e in endpoints if e["area"] == area):
            x, y, z = end["arrival_xyz"]
            floor = surface_y(triangles, x, z, y + 1)
            if floor is None or abs(floor - y) > 1:
                raise ValueError(f"{room}: unsupported arrival {end}")
        roots, _ = eh.du.render_roots(room)
        refs, _ = scene_col_refs(ce.leaf(roots))
        meshes = eh.source.resolve(sorted({p for p,_ in refs}))
        assert meshes, room
        skipped = 0
        for p, (_, payload, refusal) in meshes.items():
            assert payload and not refusal, p
            triangles, report = legacy_triangles(payload)
            assert len(triangles), p
            skipped += report['skipped_faces']
        print(f'{room}: {len(meshes)} meshes, {skipped} skipped faces', flush=True)


if __name__ == '__main__':
    check()
