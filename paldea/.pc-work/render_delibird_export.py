"""Render the exact validated game vertex lanes with the retained native rig and palette."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-integration-01')
NATIVE=ROOT.parent/'mega-delibird-native-04'
SOURCE=ROOT.parent/'mega-delibird-rig-01/MegaDelibird_AnimationReady.blend'
PORTRAIT='--portrait' in sys.argv
OUT=ROOT/('gameplay-live-01/portraits' if PORTRAIT else 'native-export-render-03')
EXPORT=ROOT/('mesh-export-live-02' if PORTRAIT else 'mesh-export-10')
OUT.mkdir(exist_ok=False)
digest=sha256(SOURCE.read_bytes()).hexdigest()
assert json.loads((ROOT/'native-assets-09/report.json').read_text())['native_mesh_readback_passed']
export=json.loads((EXPORT/'meshes.json').read_text())
meta=json.loads((NATIVE/'blender-input/native-authoring.json').read_text())
skin={b['skin_id']:b['name'] for b in meta['bones'] if b['skin_id']>=0}
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
actor=bpy.data.collections['Mega Delibird | Santa reference refinement']
rig,=[o for o in actor.objects if o.type=='ARMATURE']
materials={}
for obj in actor.objects:
    if obj.type!='MESH':continue
    for mat in obj.data.materials:
        if 'Native ' in mat.name:
            name=re.sub(r'\.\d+$','',mat.name.split('Native ',1)[1])
            materials.setdefault(name,mat.copy())
    obj.hide_render=True;obj.hide_set(True)
for name,values in export['accessory_palette'].items():
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    node=mat.node_tree.nodes['Principled BSDF']
    for prop,value in (('Base Color',values['color']),('Roughness',values['roughness']),('Metallic',values['metallic'])):
        node.inputs[prop].default_value=value
    materials[name]=mat
collection=bpy.data.collections.new('Validated native game mesh')
bpy.context.scene.collection.children.link(collection)
objects=[]
for row in export['lods'][0]['meshes']:
    d=np.load(EXPORT/row['file'])
    convert=lambda data:np.column_stack((data[:,0],-data[:,2],data[:,1]))
    mesh=bpy.data.meshes.new(row['name'])
    mesh.from_pydata(convert(d['position']).tolist(),[],d['indices'].reshape(-1,3).tolist());mesh.update()
    uv=mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:uv.data[loop.index].uv=d['uv'][loop.vertex_index]
    for part in row['parts']:
        slot=len(mesh.materials);mesh.materials.append(materials[part['material']])
        for p in mesh.polygons[part['start']//3:(part['start']+part['count'])//3]:p.material_index=slot
    for p in mesh.polygons:p.use_smooth=True
    mesh.normals_split_custom_set_from_vertices(convert(d['normal']).tolist())
    obj=bpy.data.objects.new(row['name'],mesh);collection.objects.link(obj);obj.parent=rig
    groups={int(i):obj.vertex_groups.new(name=skin[int(i)]) for i in np.unique(d['joints'][d['weights']>0])}
    for index,(joints,weights) in enumerate(zip(d['joints'],d['weights'])):
        for joint,weight in zip(joints,weights):
            if weight:groups[int(joint)].add([index],float(weight)/65535,'REPLACE')
    obj.modifiers.new('Original Delibird skin','ARMATURE').object=rig
    objects.append(obj)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=24
scene.render.threads_mode='FIXED';scene.render.threads=2
scene.render.resolution_x=800;scene.render.resolution_y=880;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
points=[obj.evaluated_get(deps).matrix_world@Vector(c) for obj in objects for c in obj.evaluated_get(deps).bound_box]
lo=Vector([min(p[a] for p in points) for a in range(3)])
hi=Vector([max(p[a] for p in points) for a in range(3)]);target=(lo+hi)/2
camera=scene.camera;camera.location=target+Vector((1.8,-3.4,.7)).normalized()*4
camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO'
rotation=camera.rotation_euler.to_matrix().transposed();screen=[rotation@(p-target) for p in points]
camera.data.ortho_scale=max(max(p.y for p in screen)-min(p.y for p in screen),
    (max(p.x for p in screen)-min(p.x for p in screen))/(800/880))*1.12
for obj in bpy.data.collections['Preview studio'].objects:
    if obj.type=='MESH' and 'ground' in obj.name.lower():obj.location.z=lo.z-.003
if PORTRAIT:
    scene.render.film_transparent=True
    scene.render.resolution_x=scene.render.resolution_y=512
    scene.render.image_settings.color_mode='RGBA'
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    target=Vector((.005,-.035,.69))*1.25
    camera.location=target+Vector((.85,-3.8,.50)).normalized()*4
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=.67*1.25
    for obj in bpy.data.collections['Preview studio'].objects:
        if obj.type=='MESH':obj.hide_render=True
scene.render.filepath=str(OUT/'normal.png');bpy.ops.render.render(write_still=True)
rare=json.loads((ROOT/'native-controls/shiny-properties.json').read_text())
purple=next(p['floats']['field/1'] for p in rare['body_a_00'] if p['name']=='BaseColorLayer2')
for name,material in materials.items():
    if name in rare:
        props={p['name']:p['floats'].get('field/1') for p in rare[name]}
        mixes=[n for n in material.node_tree.nodes if n.type=='MIX_RGB' and n.blend_type=='MIX']
        assert len(mixes)>=4
        for index,node in enumerate(mixes[:4],1):node.inputs[2].default_value=props['BaseColorLayer'+str(index)]
    elif name=='mega_ribbon':material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=purple
scene.render.filepath=str(OUT/'shiny.png')
if not PORTRAIT:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MegaDelibird_NativeMesh_Shiny.blend'))
bpy.ops.render.render(write_still=True)
assert sha256(SOURCE.read_bytes()).hexdigest()==digest
(OUT/'report.json').write_text(json.dumps(dict(exact_validated_vertex_lanes=True,
    meshes=len(objects),native_skin=True,normal_and_shiny_rendered=True,
    source_unchanged=True,in_game_render=False),indent=2)+'\n')
print('EXPORTED_GAME_MESH_PREVIEW_READY '+str(OUT),flush=True)
