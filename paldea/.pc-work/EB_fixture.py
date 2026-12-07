"""Static EB publication, interruption, immutable-link and fresh-mount regression on private D:."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import EB_dlc_rooms as eb
import DR_dlc_towns as dr
from W4Z_area_zero import no_children
from W4_area_scene import scene_paths
from za_academy_area_registry import original_registry, FILE
from W4_area_import import add_outdoor_area_row


def exercise(region, directory):
    ce = eb.ce
    chunks = eb.checkpoints(region)
    layer = next((dr.ROOT/'layers'/region).glob('fixture-sv-v3*/layer.json'))
    info = ce.read_json(layer)
    field = ce.root_path(region)
    reg = FILE.as_posix()
    stack = directory/'stack'/region/'overlay'
    old = directory/'DR/worlds'/region/'overlay'
    original, reflection = original_registry()
    _, _, subarea = scene_paths(region)
    inherited, _ = add_outdoor_area_row(original, reflection, area_id=region, scene=field,
                                         subarea=subarea, start_position=(0.,0.,0.))
    base = dict(area_id=region, sv_identity=eb.source.SV_SOURCE.identity(), registry_sha256=ce.digest(inherited),
                w4v=dict(base_area=dr.AREAS[region], layers=dr.parity.STACK_LAYERS.split(',')))
    eb.atomic_file(stack/reg, inherited)
    eb.atomic_file(stack/dr.MANIFEST, ce.json_bytes(base))
    old_reg = inherited
    rows = []
    if region == eb.KIT:
        # Use DR's serialized stubs and its original return position.
        for r in info['rows']:
            if 'p1_drm1' in r['logical_path'] or 'ce_doors' in r['logical_path']:
                target = old/r['relative_file']
                target.parent.mkdir(parents=True,exist_ok=True)
                os.link(layer.parent/r['relative_file'], target)
                rows.append(r)
        end = eb.routes()['mossui-center'][1]
        old_reg = ce.add_areas(inherited, reflection, {'p1_drm1':ce.offset_xyz(end['xyz'], end['yaw'], 2)},keep_all=True)
    fixture_area = dr.parity.AREAS[dr.AREAS[region]]['base']
    src, = [r for r in info['rows'] if r['logical_path'] == ce.root_path(fixture_area)]
    root = eb.scene.parse(ce.verified(layer.parent/src['relative_file'], src))
    root['label'] = region
    files = {}
    ce.put_scene(files, field, ce.encode_scene(root))
    for p,b in files.items():
        row = dr.metadata(p,b)
        eb.atomic_file(old/row['relative_file'], b)
        rows.append(row)
    eb.atomic_file(old/reg,old_reg)
    world = dict(base, scene=field, registry_file=reg, registry_sha256=ce.digest(old_reg), files=rows,
                 visible_sub_meshes=1, w4v=dict(base['w4v'], layers=base['w4v']['layers']+['dr']),
                 dr=dict(area=region, mode='sv', source_manifest=eb.file_hash(stack/dr.MANIFEST),
                         window=info['plan']['window']))
    eb.atomic_file(old/dr.MANIFEST,ce.json_bytes(world))
    dest = directory/'EB/worlds'/region/'overlay'
    real_link = os.link
    count = 0
    def interrupt(*args):
        nonlocal count
        count += 1
        if count == 20:
            raise InterruptedError('fixture interruption')
        real_link(*args)
    with patch.object(dr,'ROOT',directory/'DR'), patch.object(eb.source,'STAGING',directory/'stack'):
        inputs = eb.bases(region)
        try:
            with patch.object(os,'link',interrupt):
                eb.compose(region,*inputs,*chunks,dest)
        except InterruptedError:
            assert not dest.exists()
        else:
            raise AssertionError('fixture did not exercise interruption')
        manifest = eb.compose(region,*inputs,*chunks,dest)
        assert eb.compose(region,*inputs,*chunks,dest) == manifest
        assert all(ce.verified(old/r['relative_file'],r) for r in rows)
        assert (old/reg).read_bytes()==old_reg and (stack/reg).read_bytes()==inherited
        if region == eb.BB:
            data=Path(str(directory).removeprefix('\\\\?\\'))/'unified-za-qa'/eb.LABEL/'data'
            data.mkdir(parents=True)
            with patch.object(ce,'PRIVATE',data.parents[2]), patch.object(eb,'ROOT',directory/'EB'):
                eb.mount(eb.walk_mount(), data)
                from BF_spec_lint import lint_spec
                spec = Path(__file__).with_name(f'EB_{eb.LABEL}-spec.json')
                problems, _ = lint_spec(spec)
                assert not problems, problems
            assert eb.file_hash(data/reg) == manifest['registry_sha256']
            for p, expected in eb_routes().items():
                assert (data/next(k for k in FILE.parents if k.name=='romfs')/p).read_bytes() == expected
    return len(manifest['files'])


def eb_routes():
    from za_w4_area_layer import route
    return route(eb.ROOMS[eb.ACADEMY],eb.walk_mount()['travel_position'])


if __name__ == '__main__':
    no_children()
    for area in (eb.KIT, eb.BB):
        with TemporaryDirectory(dir=eb.long_path(eb.ROOT)) as tmp:
            print(area, exercise(area, Path(tmp)), 'verified', flush=True)

