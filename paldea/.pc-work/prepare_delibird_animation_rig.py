"""Prepare a uniformly scaled native Delibird rig without changing its rest skeleton."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np

WORK = Path(__file__).resolve().parent.parent
CONFIG = json.loads((WORK / 'mega-delibird-form.json').read_text())
SOURCE = Path(CONFIG['source_blend'])
OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-rig-01')
NATIVE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-native-04')

assert CONFIG['base_stat_total'] == sum(CONFIG['base_stats'].values()) == 450
assert CONFIG['types'] == ['Ice', 'Flying'] and CONFIG['ability'] == 'Refrigerate'
assert CONFIG['model_scale_relative_to_delibird'] == 1.25
source_sha = sha256(SOURCE.read_bytes()).hexdigest()
OUT.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
actor = bpy.data.collections['Mega Delibird | Santa reference refinement']
rig, = [o for o in actor.objects if o.type == 'ARMATURE']
meta = json.loads((NATIVE / 'blender-input/native-authoring.json').read_text())
skin = {b['name']: b['skin_id'] for b in meta['bones'] if b['skin_id'] >= 0}
assert len(rig.data.bones) == 134 and len(skin) == 107
assert {b.name for b in rig.data.bones if b.use_deform} == set(skin)
assert list(rig.scale) == [1., 1., 1.]
matrices = {b.name: np.array(b.matrix_local).tolist() for b in rig.data.bones}
report = []
for obj in actor.objects:
    if obj.type != 'MESH':
        continue
    assert obj.parent == rig, ('Whole-model scaling requires the mesh to follow its rig', obj.name)
    assert any(m.type == 'ARMATURE' and m.object == rig for m in obj.modifiers)
    unweighted, maximum = [], 0
    active = set()
    for v in obj.data.vertices:
        influences = [(obj.vertex_groups[g.group].name, g.weight) for g in v.groups if g.weight > 1e-7]
        if not influences:
            unweighted.append(v.index)
            continue
        assert all(name in skin for name, _ in influences), (obj.name, influences)
        assert abs(sum(w for _, w in influences) - 1) < 3e-5, (obj.name, v.index, influences)
        maximum = max(maximum, len(influences))
        active.update(name for name, _ in influences)
    assert not unweighted and maximum <= 4, (obj.name, len(unweighted), maximum)
    obj.data.calc_loop_triangles()
    materials = []
    for material in obj.data.materials:
        shader = material.node_tree.nodes.get('Principled BSDF') if material and material.use_nodes else None
        materials.append(dict(name=material.name, base_color=list(shader.inputs['Base Color'].default_value) if shader else None,
                              native_properties=dict(material.items()),
                              textures=[n.image.name for n in material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image] if shader else []))
    report.append(dict(name=obj.name, vertices=len(obj.data.vertices), triangles=len(obj.data.loop_triangles),
                       uv_layers=[l.name for l in obj.data.uv_layers], materials=materials,
                       modifiers=[dict(name=m.name, type=m.type) for m in obj.modifiers],
                       max_influences=maximum, active_bones=sorted(active), hidden=obj.hide_render))

# The game export remains in native rig coordinates; this root scale is for authoring and interchange previews.
rig.scale = (1.25,) * 3
rig['form_name'] = CONFIG['form_name']
rig['native_animation_source'] = 'pm0225_00_00; original bone names, order, rest matrices and skin IDs'
rig['native_form_model_scale'] = 1.25
rig['scale_export_note'] = 'Native geometry exports in rig coordinates; apply 1.25 once in the form model parameters.'
rig['ability'] = CONFIG['ability']
rig['mega_stone'] = CONFIG['mega_stone']
assert {b.name: np.array(b.matrix_local).tolist() for b in rig.data.bones} == matrices
bpy.context.preferences.filepaths.save_version = 0
dest = OUT / 'MegaDelibird_AnimationReady.blend'
rig_name = rig.name
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
bpy.ops.wm.open_mainfile(filepath=str(dest))
saved = bpy.data.objects[rig_name]
assert list(saved.scale) == [1.25] * 3 and len(saved.data.bones) == 134
assert {b.name: np.array(b.matrix_local).tolist() for b in saved.data.bones} == matrices
assert sha256(SOURCE.read_bytes()).hexdigest() == source_sha
result = dict(blend=str(dest), source_blend=str(SOURCE), source_sha256=source_sha,
              source_unchanged=True, native_bones=134, deform_joints=107, shared_native_rest_skeleton=True,
              uniform_preview_scale=1.25, native_animation_imported=False, native_in_game_tested=False,
              objects=report)
(OUT / 'rig-report.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(blend=str(dest), scale=1.25, objects=[{k:r[k] for k in ('name','vertices','triangles','max_influences')} for r in report])), flush=True)
