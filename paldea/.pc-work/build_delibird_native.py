"""Author the Mega revision from the user's real, private Z-A Delibird mesh and rig."""
from hashlib import sha256
import json
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from delibird_geometry import close_uv_seams, transported_normals

ROOT=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-native-04')
SOURCE=ROOT/'blender-input'
OUT=ROOT/'authoring'
OUT.mkdir(exist_ok=True)
data=json.loads((SOURCE/'native-authoring.json').read_text())
assert data['game_derived_private_only'] is True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.render.fps=24
scene.frame_start=1
scene.frame_end=49
CONVERT=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
ALIGN=Matrix.Rotation(-pi/2,4,'Z')


def convert(point):
    return Vector((point[0],-point[2],point[1]))


images={}
for original,filename in data['textures'].items():
    im=bpy.data.images.load(str(SOURCE/filename),check_existing=True)
    im.colorspace_settings.name='sRGB' if '_alb.' in original else 'Non-Color'
    images[original]=im
pixels={}


def sample(name,uv):
    im=images[name]
    if name not in pixels:
        buf=np.empty(im.size[0]*im.size[1]*4,np.float32)
        im.pixels.foreach_get(buf)
        pixels[name]=buf.reshape(im.size[1],im.size[0],4)
    mapped=1-np.abs(uv%2-1)
    u=np.clip((mapped[:,0]*im.size[0]).astype(int),0,im.size[0]-1)
    v=np.clip((mapped[:,1]*im.size[1]).astype(int),0,im.size[1]-1)
    return pixels[name][v,u]


def properties(name):
    return {p['name']:(p['floats']['field/1'] if 'field/1' in p['floats'] else p.get('scalar'))
            for p in data['material_properties'][name]}


def native_color(name,uv):
    row=next(m for m in data['materials'] if m['name']==name)
    bindings={p['role']:p['filename'] for p in row['textures']}
    props=properties(name)
    sx,sy,ox,oy=props.get('UVScaleOffset',[1,1,0,0])
    mapped=uv*np.array((sx,sy))+np.array((ox,oy))
    rgb=sample(bindings['BaseColorMap'],mapped)[:,:3]
    color=np.ones_like(rgb)*props.get('BaseColor',[1,1,1,1])[:3]
    mask=sample(bindings['LayerMaskMap'],mapped)
    for i in range(4):
        scale=props.get('LayerMaskScale'+str(i+1),1)
        scale=1 if scale is None else scale
        factor=np.clip(mask[:,i:i+1]*scale,0,1)
        tint=props.get('BaseColorLayer'+str(i+1),[1,1,1,1])[:3]
        color=color*(1-factor)+np.array(tint)*factor
    return rgb*color


materials={}
for row in data['materials']:
    mat=bpy.data.materials.new('Native '+row['name'])
    mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    p=nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.22 if 'eye' in row['name'] else .78
    p.inputs['Specular IOR Level'].default_value=.4 if 'eye' in row['name'] else .2
    bindings={entry['role']:entry['filename'] for entry in row['textures']}
    props=properties(row['name'])
    coords=nodes.new('ShaderNodeTexCoord')
    def mapped_uv(key):
        sx,sy,ox,oy=props.get(key,[1,1,0,0])
        scale=nodes.new('ShaderNodeVectorMath')
        scale.operation='MULTIPLY_ADD'
        links.new(coords.outputs['UV'],scale.inputs[0])
        scale.inputs[1].default_value=(sx,sy,1)
        scale.inputs[2].default_value=(ox,oy,0)
        split=nodes.new('ShaderNodeSeparateXYZ')
        links.new(scale.outputs[0],split.inputs[0])
        combine=nodes.new('ShaderNodeCombineXYZ')
        for axis in ('X','Y'):
            mirror=nodes.new('ShaderNodeMath')
            mirror.operation='PINGPONG'
            links.new(split.outputs[axis],mirror.inputs[0])
            mirror.inputs[1].default_value=1
            links.new(mirror.outputs[0],combine.inputs[axis])
        return combine.outputs[0]
    color_uv=mapped_uv('UVScaleOffset')
    alb=bindings['BaseColorMap']
    tex=nodes.new('ShaderNodeTexImage')
    tex.image=images[alb]
    tex.extension='EXTEND'
    links.new(color_uv,tex.inputs['Vector'])
    mask=nodes.new('ShaderNodeTexImage')
    mask.image=images[bindings['LayerMaskMap']]
    mask.extension='EXTEND'
    mask_uv=color_uv
    links.new(mask_uv,mask.inputs['Vector'])
    split=nodes.new('ShaderNodeSeparateColor')
    links.new(mask.outputs['Color'],split.inputs['Color'])
    base=nodes.new('ShaderNodeRGB')
    base.outputs[0].default_value=props.get('BaseColor',[1,1,1,1])
    color=base.outputs[0]
    for i,channel in enumerate([split.outputs['Red'],split.outputs['Green'],split.outputs['Blue'],mask.outputs['Alpha']]):
        factor=nodes.new('ShaderNodeMath')
        factor.operation='MULTIPLY'
        factor.use_clamp=True
        links.new(channel,factor.inputs[0])
        factor.inputs[1].default_value=props.get('LayerMaskScale'+str(i+1),1) or 0
        mix=nodes.new('ShaderNodeMixRGB')
        links.new(factor.outputs[0],mix.inputs[0])
        links.new(color,mix.inputs[1])
        mix.inputs[2].default_value=props.get('BaseColorLayer'+str(i+1),[1,1,1,1])
        color=mix.outputs[0]
    multiply=nodes.new('ShaderNodeMixRGB')
    multiply.blend_type='MULTIPLY'
    multiply.inputs[0].default_value=1
    links.new(color,multiply.inputs[1])
    links.new(tex.outputs['Color'],multiply.inputs[2])
    links.new(multiply.outputs[0],p.inputs['Base Color'])
    normal=bindings.get('NormalMap')
    if normal in images:
        n=nodes.new('ShaderNodeTexImage')
        n.image=images[normal]
        n.extension='EXTEND'
        links.new(mapped_uv('UVScaleOffsetNormal'),n.inputs['Vector'])
        nmap=nodes.new('ShaderNodeNormalMap')
        nmap.inputs['Strength'].default_value=.45
        links.new(n.outputs['Color'],nmap.inputs['Color'])
        links.new(nmap.outputs['Normal'],p.inputs['Normal'])
    mat['native_shader_note']='Native texture inputs; Blender preview approximates the game shader.'
    materials[row['name']]=mat

worlds=[]
for i,bone in enumerate(data['bones']):
    blocks=bone['float_blocks']
    scale=Vector(blocks['table/1/field/0'])
    rotation=Euler(blocks['table/1/field/1'],'XYZ').to_quaternion()
    position=Vector(blocks['table/1/field/2'])
    local=Matrix.LocRotScale(position,rotation,scale)
    parent=bone['parent']
    assert -1<=parent<i
    worlds.append(worlds[parent]@local if parent>=0 else local)
skin={b['skin_id']:b['name'] for b in data['bones'] if b['skin_id']>=0}
assert set(skin)==set(range(107))
bind_errors=[]
for bone,world in zip(data['bones'],worlds):
    if bone['skin_id']<0:
        continue
    columns=data['companion_float_blocks'][bone['skin_id']]
    inverse=Matrix.Identity(4)
    for column in range(4):
        for row in range(3):
            inverse[row][column]=columns[str(column)][row]
    residual=world@inverse
    error=max(abs(residual[i][j]-float(i==j)) for i in range(4) for j in range(4))
    bind_errors.append(error)
assert max(bind_errors)<.0001, ('Native rest matrices do not match original inverse binds',max(bind_errors))


def mega_shape(name,position,uv,item,tri,joints,weighted):
    p=position.copy()
    if 'face_mesh' in name:
        rgb=np.zeros((len(position),3))
        for start,count,material in item['material_ranges']:
            ids=np.unique(tri[start//3:(start+count)//3])
            rgb[ids]=native_color(material,uv[ids])
        white=np.clip((rgb.min(axis=1)/(rgb.max(axis=1)+1e-6)-.65)/.15,0,1)
        front=np.clip((p[:,2]-.035)/.09,0,1)
        beard_weight=(weighted*np.isin(joints,[69,70])).sum(axis=1)
        lower=np.clip((.59-p[:,1])/.31,0,1)*beard_weight*front
        lobes=.5+.5*np.exp(-((abs(p[:,0])-.115)/.075)**2)
        p[:,1]-=.13*lower**2*lobes
        p[:,1]+=.13*lower**2*np.exp(-(position[:,0]/.035)**2)
        p[:,0]*=1+.45*lower
        p[:,2]+=.025*lower
        brow_weight=(weighted*np.isin(joints,[71,72,73,74])).sum(axis=1)
        brow=np.clip((position[:,1]-.70)/.22,0,1)*brow_weight
        p[:,1]-=.12*brow
        p[:,0]*=1+.15*brow
        p[:,2]+=.03*brow
        red=np.clip((rgb[:,0]-np.maximum(rgb[:,1],rgb[:,2])-.15)/.25,0,1)
        crest=np.clip((position[:,1]-.745)/.055,0,1)*red
        p[:,1]+=.16*crest**2
        p[:,0]+=.075*crest**3
        p[:,2]-=.025*crest**2
    elif 'tail_mesh' in name:
        bag=np.clip((-p[:,2]-.045)/.20,0,1)
        p[:,0]=.09+(p[:,0]-.09)*(1+.23*bag)
        p[:,1]=-.014+(p[:,1]+.014)*(1+.40*bag)
        p[:,2]-=.065*bag
    elif 'body_mesh' in name:
        torso=np.clip((.5-p[:,1])/.3,0,1)*np.clip((.26-abs(p[:,0]))/.08,0,1)
        p[:,0]*=1+.06*torso
    # UV and normal seams duplicate positions; both sides must receive one displacement.
    return close_uv_seams(position,p)


def make_actor(title,is_mega):
    col=bpy.data.collections.new(title)
    scene.collection.children.link(col)
    armature=bpy.data.armatures.new(title+' native skeleton')
    rig=bpy.data.objects.new(title+' rig',armature)
    col.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for bone,world in zip(data['bones'],worlds):
        eb=armature.edit_bones.new(bone['name'])
        eb.matrix=CONVERT@world@ALIGN
        eb.length=.035 if 'eyelid' not in bone['name'] else .014
        if bone['parent']>=0:
            eb.parent=armature.edit_bones[data['bones'][bone['parent']]['name']]
        eb.use_deform=bone['skin_id']>=0
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    rig.show_in_front=True
    armature.display_type='STICK'
    for title,match in [('Face',lambda n:'eyelid' in n or n in ('head','jaw')),
                        ('Feathers',lambda n:'hair' in n or 'feeler' in n),
                        ('Wings',lambda n:any(t in n for t in ('arm','hand','shoulder'))),
                        ('Tail sack',lambda n:'tail' in n),('Legs',lambda n:'leg' in n or 'foot' in n)]:
        group=armature.collections.new(title)
        for bone in armature.bones:
            if match(bone.name):
                group.assign(bone)
    objects=[]
    checks=[]
    for item in data['geometry']:
        raw=np.load(SOURCE/item['file'])
        position=raw['position'].copy()
        original=position.copy()
        tri=raw['triangles']
        if is_mega:
            position=mega_shape(item['name'],position,raw['uv'],item,tri,raw['joints'],raw['weights'])
        mesh=bpy.data.meshes.new(item['name'])
        mesh.from_pydata([convert(p) for p in position],[],tri.tolist())
        mesh.update()
        assert not mesh.validate(), 'Native geometry needed repair'
        uv_layer=mesh.uv_layers.new(name='Native UV')
        material_names=[name for _,_,name in item['material_ranges']]
        for name in material_names:
            mesh.materials.append(materials[name])
        for material_index,(start,count,_) in enumerate(item['material_ranges']):
            for poly in list(mesh.polygons)[start//3:(start+count)//3]:
                poly.material_index=material_index
        for poly in mesh.polygons:
            poly.use_smooth=True
            for loop in poly.loop_indices:
                index=mesh.loops[loop].vertex_index
                u,v=raw['uv'][index]
                uv_layer.data[loop].uv=(float(u),float(v))
        unchanged=np.max(np.linalg.norm(position-original,axis=1))<1e-8
        normals=raw['normal'] if unchanged else transported_normals(original,position,tri,raw['normal'])
        mesh.normals_split_custom_set_from_vertices([convert(n) for n in normals])
        obj=bpy.data.objects.new(item['name'],mesh)
        col.objects.link(obj)
        obj.parent=rig
        for key,name in skin.items():
            obj.vertex_groups.new(name=name)
        for index,(ids,weighted) in enumerate(zip(raw['joints'],raw['weights'])):
            for key,w in zip(ids,weighted):
                if w>0:
                    obj.vertex_groups[skin[int(key)]].add([index],float(w),'REPLACE')
        modifier=obj.modifiers.new('Original Z-A skin weights','ARMATURE')
        modifier.object=rig
        if 'eye_b_mesh' in item['name']:
            obj.hide_render=True
            obj.hide_set(True)
        obj['source']='User local Legends Z-A 2.0.2 Delibird; private authoring only'
        objects.append(obj)
        before=np.linalg.norm(np.cross(original[tri[:,1]]-original[tri[:,0]],original[tri[:,2]]-original[tri[:,0]]),axis=1)
        after=np.linalg.norm(np.cross(position[tri[:,1]]-position[tri[:,0]],position[tri[:,2]]-position[tri[:,0]]),axis=1)
        assert np.isfinite(position).all() and np.all(after[before>1e-10]>1e-11)
        checks.append(dict(mesh=item['name'],vertices=len(position),triangles=len(tri),original_faces_and_uvs_preserved=True,
            maximum_authored_vertex_offset=float(np.linalg.norm(position-original,axis=1).max())))
    for name in ('left_arm_01','right_arm_01'):
        pb=rig.pose.bones[name]
        pb.rotation_mode='QUATERNION'
        rest=pb.bone.matrix_local.to_quaternion()
        angle=-.55 if pb.bone.head_local.x>0 else .55
        pb.rotation_quaternion=rest.inverted()@Quaternion((0,-1,0),angle)@rest
    jaw=rig.pose.bones['jaw']
    jaw.rotation_mode='QUATERNION'
    basis=jaw.bone.matrix_local.to_quaternion()
    jaw.rotation_quaternion=basis.inverted()@Quaternion((1,0,0),-.35)@basis
    return col,rig,objects,checks


original,orig_rig,orig_objects,_=make_actor('Original Z-A Delibird reference',False)
mega,mega_rig,mega_objects,checks=make_actor('Mega Delibird | native mesh redesign',True)
report=dict(geometry_checks=checks,original_native_joint_names_and_weights_retained=True,
    native_joint_records=len(data['bones']),native_deform_joints=len(skin),game_derived_private_only=True,
    maximum_native_inverse_bind_residual=max(bind_errors),
    preview_eye_parallax_uv_offset=[0,0],
    comparison_pose='Authored neutral jaw and wing pose; native idle animation not imported',
    original_game_files_changed=False,material_preview='Blender PBR approximation of native texture inputs',
    native_mod_installed=False,new_mega_slot_registered=False,visual_quality_approved=False)
print('NATIVE_IMPORT_CHECK '+json.dumps(report),flush=True)

studio=bpy.data.collections.new('Preview studio')
scene.collection.children.link(studio)


def place(obj):
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    studio.objects.link(obj)


bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.021))
floor=bpy.context.object
place(floor)
mat=bpy.data.materials.new('Neutral studio')
mat.use_nodes=True
mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.15,.18,.19,1)
mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1
floor.data.materials.append(mat)
for name,loc,power,size in [('Key',(-2,-3,3),170,3),('Fill',(2,-1,2),65,3),('Rim',(1,2,3),180,2)]:
    light=bpy.data.lights.new(name,'AREA')
    light.energy=power
    light.size=size
    obj=bpy.data.objects.new(name,light)
    studio.objects.link(obj)
    obj.location=loc
    obj.rotation_euler=(Vector((0,0,.5))-obj.location).to_track_quat('-Z','Y').to_euler()
camera=bpy.data.objects.new('Comparison camera',bpy.data.cameras.new('Comparison camera'))
studio.objects.link(camera)
camera.data.type='ORTHO'
scene.camera=camera
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.45,.5,.6,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=2
scene.render.resolution_x=1000
scene.render.resolution_y=1100
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'


def camera_at(location,target,scale):
    camera.location=location
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=scale


original.hide_render=True
original.hide_viewport=True
camera_at((1.8,-3.4,1.25),(0,0,.52),1.32)
for im in images.values():
    im.pack()
bpy.ops.object.select_all(action='DESELECT')
mega_rig.select_set(True)
bpy.context.view_layer.objects.active=mega_rig
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MegaDelibird_Native_Rebuild.blend'))
(OUT/'native-rebuild-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

original.hide_viewport=False
for title,collection in [('mega',mega),('original',original)]:
    mega.hide_render=title!='mega'
    original.hide_render=title!='original'
    scene.render.filepath=str(OUT/(title+'.png'))
    print('NATIVE_RENDER '+title,flush=True)
    bpy.ops.render.render(write_still=True)

mega.hide_render=False
original.hide_render=False
orig_rig.location.x=-.56
mega_rig.location.x=.56
scene.render.resolution_x=1600
scene.render.resolution_y=1050
camera_at((0,-4,1.1),(0,0,.52),2.25)
scene.render.filepath=str(OUT/'original-and-mega.png')
bpy.ops.render.render(write_still=True)
print('PRIVATE_NATIVE_REBUILD_COMPLETE '+str(OUT),flush=True)
