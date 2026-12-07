"""Create and render the Mega's authentic native Delibird shiny palette privately."""
from hashlib import sha256
import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-integration-01')
SOURCE=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-rig-01\MegaDelibird_AnimationReady.blend')
OUT=ROOT/'shiny-02'
OUT.mkdir(exist_ok=False)
source_hash=sha256(SOURCE.read_bytes()).hexdigest()
rare=json.loads((ROOT/'native-controls/shiny-properties.json').read_text())
purple=next(p['floats']['field/1'] for p in rare['body_a_00'] if p['name']=='BaseColorLayer2')
assert purple[2]>purple[0]>purple[1]
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
actor=bpy.data.collections['Mega Delibird | Santa reference refinement']
rig,=[o for o in actor.objects if o.type=='ARMATURE']
assert list(rig.scale)==[1.25]*3
scene=bpy.context.scene
scene.render.resolution_x=1000;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=32
scene.render.threads_mode='FIXED';scene.render.threads=2
scene.render.image_settings.file_format='PNG'
deps=bpy.context.evaluated_depsgraph_get()
points=[]
for obj in actor.objects:
    if obj.type=='MESH' and not obj.hide_render:
        ev=obj.evaluated_get(deps)
        points += [ev.matrix_world@Vector(c) for c in ev.bound_box]
minimum=Vector([min(p[a] for p in points) for a in range(3)])
maximum=Vector([max(p[a] for p in points) for a in range(3)])
target=(minimum+maximum)/2
camera=scene.camera
camera.location=target+Vector((1.8,-3.4,.70)).normalized()*4
camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO'
rotation=camera.rotation_euler.to_matrix().transposed()
screen=[rotation@(p-target) for p in points]
width=max(p.x for p in screen)-min(p.x for p in screen)
height=max(p.y for p in screen)-min(p.y for p in screen)
camera.data.ortho_scale=max(height,width/(1000/1100))*1.12
for obj in bpy.data.collections['Preview studio'].objects:
    if obj.type=='MESH' and 'ground' in obj.name.lower():
        obj.location.z=minimum.z-.003
bpy.context.preferences.filepaths.save_version=0
scene.render.filepath=str(OUT/'normal.png')
bpy.ops.render.render(write_still=True)
modified={}
for obj in actor.objects:
    if obj.type!='MESH':continue
    for slot in obj.material_slots:
        old=slot.material
        if old.name in modified:
            slot.material=modified[old.name]
            continue
        material=old.copy();material.name=old.name+' | Shiny'
        slot.material=material;modified[old.name]=material
        if 'Native ' in old.name:
            native=old.name.split('Native ',1)[1].split('.')[0]
            if native not in rare:continue
            props={p['name']:p['floats'].get('field/1') for p in rare[native]}
            mixes=[n for n in material.node_tree.nodes if n.type=='MIX_RGB' and n.blend_type=='MIX']
            assert len(mixes)>=4,(native,len(mixes))
            for index,node in enumerate(mixes[:4],1):
                node.inputs[2].default_value=props['BaseColorLayer'+str(index)]
        elif old.name.startswith('Mega ribbon | native red'):
            material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=purple
rig['shiny_variant']=True
rig['shiny_palette_source']='Original Z-A pm0225_00_00_rare.trmtr'
scene.render.filepath=str(OUT/'shiny.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MegaDelibird_Shiny.blend'))
bpy.ops.render.render(write_still=True)
assert len(rig.data.bones)==134 and list(rig.scale)==[1.25]*3
assert sha256(SOURCE.read_bytes()).hexdigest()==source_hash
(OUT/'report.json').write_text(json.dumps(dict(shiny_blend=str(OUT/'MegaDelibird_Shiny.blend'),
    normal_preview=str(OUT/'normal.png'),shiny_preview=str(OUT/'shiny.png'),
    original_native_shiny_palette=True,shiny_ribbon_matches_plumage=True,purple_rgba=purple,
    normal_source_unchanged=True,scale=1.25,in_game_shiny_switch_verified=False),indent=2)+'\n')
print('SHINY_PREVIEW_READY '+str(OUT),flush=True)
