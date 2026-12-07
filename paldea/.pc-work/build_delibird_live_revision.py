"""Stage the finished geometry and the complete form-specific motion closure."""
import json
from pathlib import Path
import shutil
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_delibird_native_assets as native
from build_delibird_gameplay_revision import cfg_scale, unscale_bounds
from delibird_mega_animation import local_motions
from fit_delibird_live_rig import export_fitted
from register_delibird_mega import SOURCE, P_CATALOG, P_MEGA, catalog, mega
from violet_scene_dependencies import Archive, _Budget, fnv
from za_native_trace_packs import INPUT, load_archive_index

OUT = native.ROOT/'gameplay-live-02'
SACK_OUT = native.ROOT/'gameplay-sack-02'


def main():
    sack_only = sys.argv[1:] == ['--sack-only']
    out = SACK_OUT if sack_only else OUT
    index = json.loads((native.NATIVE/'reference-index.json').read_text())['za']['members']
    by_key = {r['key']:Path(r['private_file']) for r in index}
    stock = lambda name: by_key[f'{fnv(native.SOURCE_FOLDER+name):016x}'].read_bytes()
    stage = native.ROOT/('mesh-export-live-05' if sack_only else 'mesh-export-live-03')
    meta = json.loads((native.NATIVE/'blender-input/native-authoring.json').read_text())
    grip = json.loads((native.NATIVE/'authoring-santa-42/bell-cord-report.json').read_text())
    fitted = export_fitted(native.EXPORT, stage, meta, grip)
    native.EXPORT = stage

    stem, dest = native.STEM, native.DEST_FOLDER
    files = {}
    if not sack_only:
        romfs = INPUT/'za/romfs.bin'
        _, owners, _, _ = load_archive_index(romfs)
        with romfs.open('rb') as stream:
            arc = Archive(romfs, stream, _Budget())
            files = local_motions(arc, owners, native.SOURCE_FOLDER, dest)
            owner, = [n for n in owners if n and stem+stem+'_base.trmdt' in n]
            name = stem+'.trmmt'
            _, files[dest+name] = arc.member(owner, fnv(native.SOURCE_FOLDER+name), decode=True)
        files[dest+stem+'.trskl'] = stock(stem+'.trskl')
        files[dest+stem+'.trpokecfg'] = cfg_scale(stock(stem+'.trpokecfg'), 1.25)
    msh, mbf = stock(stem+'.trmsh'), stock(stem+'.trmbf')
    (_, _, streams), *_ = native.read_pairs(msh, mbf, _Budget(), expected=5,
                                           buffer_name=(stem+'.trmbf').encode(), stream_limit=16*1024**2)
    triangle = np.frombuffer(streams[0], '<u2').reshape(-1,3)
    points = np.ndarray((len(streams[1])//48,3), '<f4', buffer=streams[1], strides=(48,4))
    normals = np.ndarray((len(points),3), '<f2', buffer=streams[1], offset=12, strides=(48,2))
    reverse = float(np.sum(np.cross(points[triangle[:,1]]-points[triangle[:,0]],
                                    points[triangle[:,2]]-points[triangle[:,0]])*normals[triangle].mean(axis=1))) < 0
    for lod in fitted['lods']:
        suffix = '' if lod['lod'] == 0 else f"_lod{lod['lod']}"
        mesh_name, buffer_name = stem+suffix+'.trmsh', stem+suffix+'.trmbf'
        mesh = unscale_bounds(native.write_mesh(msh, lod['meshes'], buffer_name), mesh=True)
        buffer = native.write_buffer(mbf, lod['meshes'], reverse)
        pairs = native.read_pairs(mesh, buffer, _Budget(), expected=5, buffer_name=buffer_name.encode(),
                                  stream_limit=16*1024**2)
        for (name, _, streams), row in zip(pairs, lod['meshes'], strict=True):
            assert name.decode() == row['name'] and len(streams[1]) == 48*row['vertices']
            weights = np.ndarray((row['vertices'],4), '<u2', buffer=streams[1], offset=40, strides=(48,2))
            assert np.array_equal(weights, np.load(stage/row['file'])['weights'])
        files[dest+mesh_name], files[dest+buffer_name] = mesh, buffer
    model = unscale_bounds(native.model_bounds(stock(stem+'.trmdl'), fitted['lods'][0]['meshes']))
    files[dest+stem+'.trmdl'] = files[dest+'pm0225_51_00.trmdl'] = model
    if not sack_only:
        control = json.loads((SOURCE/'index.json').read_text())['members']
        mapping = {row['path']:Path(row['private_file']) for row in control if row['path'] in (P_CATALOG,P_MEGA)}
        files[P_CATALOG] = catalog(mapping[P_CATALOG].read_bytes(), local_controller=True)
        files[P_MEGA] = mega(mapping[P_MEGA].read_bytes(), presentation_species=334)
    if sack_only:
        assert len(files) == 10 and all(name.startswith(dest) for name in files)
    out.mkdir()
    for relative, raw in files.items():
        target = out/'romfs'/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    if not sack_only:
        previous = native.ROOT/'gameplay-live-01'
        shutil.copytree(previous/'portraits', out/'portraits')
        icon = Path('romfs')/dest/'icon'
        shutil.copytree(previous/icon, out/icon)
    result = dict(files=len(files), stock_bind_pose=True, model_cfg_factor=1.25,
                  native_mega_gesture_clip=['00310_appeal01', '20310_appeal01'],
                  fit=fitted['live_hand_attachment'])
    (out/'asset-receipt.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
