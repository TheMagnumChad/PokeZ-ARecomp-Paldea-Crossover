"""Sample rest geometry and native skin lanes for four private game LODs."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-integration-01')
OUT=ROOT/'mesh-export-10'
SOURCE=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-rig-01\MegaDelibird_AnimationReady.blend')
NATIVE=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-native-04')
OUT.mkdir(exist_ok=False)
source_hash=sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
actor=bpy.data.collections['Mega Delibird | Santa reference refinement']
rig,=[o for o in actor.objects if o.type=='ARMATURE']
assert list(rig.scale)==[1.25]*3
meta=json.loads((NATIVE/'blender-input/native-authoring.json').read_text())
skin={b['name']:b['skin_id'] for b in meta['bones'] if b['skin_id']>=0}
assert len(skin)==107
skin_names={i:n for n,i in skin.items()}
bone_heads=np.array([rig.data.bones[skin_names[i]].head_local[:] for i in range(107)])
affected=np.zeros((107,107),dtype=np.float64)
ancestors={}
for name,index in skin.items():
    bone=rig.data.bones[name]
    for child in [bone,*bone.children_recursive]:
        if child.name in skin: affected[index,skin[child.name]]=1
    ancestors[index]=[skin[p.name] for p in bone.parent_recursive if p.name in skin]
rig.data.pose_position='REST'
for obj in actor.objects:
    for mod in obj.modifiers:
        if mod.type=='ARMATURE': mod.show_viewport=False


def native_face_topology(obj):
    """Keep independently skinned feathers separate and round only the upper crest/hat."""
    deps=bpy.context.evaluated_depsgraph_get()
    evaluated=obj.evaluated_get(deps);preview=evaluated.to_mesh()
    reference=BVHTree.FromPolygons([v.co.copy() for v in preview.vertices],
        [tuple(p.vertices) for p in preview.polygons],all_triangles=False)
    evaluated.to_mesh_clear()
    old=obj.data;normals=[Vector((0,0,1)) for _ in old.vertices]
    for loop,normal in zip(old.loops,old.corner_normals):normals[loop.vertex_index]=normal.vector.copy()
    original_count=len(old.vertices)
    obj.data=old.copy()
    for mod in obj.modifiers:
        if mod.type in ('WELD','SUBSURF'):mod.show_viewport=False
    mesh=bmesh.new();mesh.from_mesh(obj.data)
    deform=mesh.verts.layers.deform.active
    assert deform is not None
    def bones(vertices):
        return {index for v in vertices for index,weight in v[deform].items() if weight>1e-7}
    siblings={}
    for edge in mesh.edges:
        coords=tuple(sorted(tuple(round(c,7) for c in v.co) for v in edge.verts))
        siblings.setdefault(coords,[]).append(edge)
    edges=[]
    for matches in siblings.values():
        if all(min(v.co.z for v in e.verts)>.73 and all(len(bones(f.verts))<=4 for f in e.link_faces) for e in matches):
            edges.extend(matches)
    assert edges, 'The Santa cap needs a rounded native export silhouette'
    bmesh.ops.subdivide_edges(mesh,edges=edges,cuts=3,use_grid_fill=True)
    mesh.verts.index_update()
    projected={}
    for v in mesh.verts:
        if v.co.z>.73:
            location,normal,_,distance=reference.find_nearest(v.co)
            assert location is not None and distance<.05
            v.co=location;projected[v.index]=normal
    bmesh.ops.triangulate(mesh,faces=list(mesh.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
    mesh.to_mesh(obj.data);mesh.free();obj.data.update()
    for p in obj.data.polygons:p.use_smooth=True
    smooth_normals=[projected.get(v.index,normals[v.index] if v.index<original_count else v.normal) for v in obj.data.vertices]
    obj.data.normals_split_custom_set_from_vertices(smooth_normals)
    for v in obj.data.vertices:
        assert sum(g.weight>1e-7 for g in v.groups)<=4, ('Hat subdivision must retain native skin limits',v.index)
    return dict(original_vertices=original_count,export_vertices=len(obj.data.vertices),
                original_feather_skin_preserved=True,hat_subdivision_cuts=3)


face_report=native_face_topology(next(o for o in actor.objects if 'face_mesh' in o.name))


def material_name(material):
    if 'Native ' in material.name:
        name=re.sub(r'\.\d+$','',material.name.split('Native ',1)[1])
        assert name in {m['name'] for m in meta['materials']}, material.name
        return name
    shader=material.node_tree.nodes.get('Principled BSDF')
    color=list(shader.inputs['Base Color'].default_value)
    name=('mega_ribbon' if color[0]>color[1]*3 and color[0]>.1 else
          'mega_white' if min(color[:3])>.3 else
          'mega_gold' if shader.inputs['Metallic'].default_value>.5 else 'mega_ink')
    palette[name]=dict(color=color,roughness=shader.inputs['Roughness'].default_value,
                       metallic=shader.inputs['Metallic'].default_value)
    return name


def quantize(weights):
    w=np.asarray(weights,dtype=np.float64)
    w=w/w.sum()
    raw=w*65535
    integer=np.floor(raw).astype(np.int64)
    order=np.argsort(-(raw-integer),kind='stable')
    integer[order[:65535-int(integer.sum())]]+=1
    assert int(integer.sum())==65535 and np.all(integer>=0)
    return integer.astype('<u2')


def four_joint_skin(influences,point):
    original=np.zeros(107)
    for bone,weight in influences:original[bone]=weight
    radius=np.linalg.norm(bone_heads-np.asarray(point),axis=1)
    target=(affected@original)*radius
    kept=dict(influences[:4])
    for bone,weight in influences[4:]:
        parent=next((a for a in ancestors[bone] if a in kept),None)
        if parent is None:parent=min(kept,key=lambda k:np.linalg.norm(bone_heads[bone]-bone_heads[k]))
        kept[parent]+=weight
    def deviation(ids,weights):
        return float(np.max(np.abs((affected[:,ids]@weights)*radius-target)))
    best=deviation(list(kept),np.array(list(kept.values())))
    if best>=.003:
        # Choose four original joints by articulation error, preserving the sum and nonnegative weights.
        for subset in combinations([i for i,_ in influences[:10]],4):
            design=affected[:,subset]*radius[:,None]
            gram=design.T@design
            system=np.block([[gram,np.ones((4,1))],[np.ones((1,4)),np.zeros((1,1))]])
            rhs=np.r_[design.T@target,1.]
            weights=np.linalg.lstsq(system,rhs,rcond=None)[0][:4]
            if np.min(weights)<-1e-7:continue
            weights=np.maximum(weights,0);weights/=weights.sum()
            error=deviation(list(subset),weights)
            if error<best:
                best=error;kept=dict(zip(subset,weights))
        assert best<.005, ('Native four-joint skin changes articulation too far',point,influences,best)
    return kept,best


palette={}
all_lods=[]
errors=[]
skin_loss=0.
skin_pose_error=0.
deps=bpy.context.evaluated_depsgraph_get()
for lod,bag_ratio in enumerate((.25,.125,.0625,.03125)):
    groups={}
    reports=[]
    for obj in actor.objects:
        if obj.type!='MESH': continue
        bag='tail_mesh' in obj.name
        before=None
        decimate=None
        if bag:
            base=obj.evaluated_get(deps).to_mesh()
            before=(np.array([v.co[:] for v in base.vertices]),[tuple(p.vertices) for p in base.polygons])
            obj.evaluated_get(deps).to_mesh_clear()
        if bag or (lod>0 and not obj.name.startswith('pm0225_')):
            decimate=obj.modifiers.new('Game LOD collapse','DECIMATE')
            decimate.ratio=bag_ratio if bag else (1.,.72,.48,.32)[lod]
            decimate.use_collapse_triangulate=True
        deps.update()
        evaluated=obj.evaluated_get(deps)
        mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=deps)
        assert mesh.uv_layers
        if any(len(p.vertices)>4 for p in mesh.polygons):
            triangles=bmesh.new();triangles.from_mesh(mesh)
            bmesh.ops.triangulate(triangles,faces=list(triangles.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
            triangles.to_mesh(mesh);triangles.free();mesh.update()
        uvname=mesh.uv_layers.active.name
        mesh.calc_loop_triangles()
        mesh.calc_tangents(uvmap=uvname)
        local=rig.matrix_world.inverted()@obj.matrix_world
        rotate=local.to_3x3().inverted().transposed()
        vertices=np.array([v.co[:] for v in mesh.vertices])
        if bag:
            tree=BVHTree.FromPolygons([Vector(v) for v in vertices],[tuple(p.vertices) for p in mesh.polygons],all_triangles=False)
            samples=before[0][np.linspace(0,len(before[0])-1,min(4096,len(before[0])),dtype=int)]
            maximum=max(tree.find_nearest(Vector(v))[3] for v in samples)
            assert maximum < (.002,.004,.008,.014)[lod], ('Bag LOD changes the authored silhouette',lod,maximum)
            errors.append(dict(lod=lod,maximum_sampled_surface_error=maximum))
        original=obj.name.startswith('pm0225_')
        group_name=re.sub(r'\.\d+$','',obj.name) if original else None
        dedup={}
        vertex_skin={}
        for triangle in mesh.loop_triangles:
            material=material_name(mesh.materials[triangle.material_index])
            key=group_name or ('pm0225_00_00_face_mesh_shape' if material=='mega_white'
                               else 'pm0225_00_00_tail_mesh_shape')
            group=groups.setdefault(key,dict(name=key,materials={},vertices=[]))
            indices=group['materials'].setdefault(material,[])
            for loop_id in triangle.loops:
                loop=mesh.loops[loop_id]; v=mesh.vertices[loop.vertex_index]
                p=local@v.co
                n=(rotate@loop.normal).normalized()
                tangent=(local.to_3x3()@loop.tangent).normalized()
                uv=mesh.uv_layers.active.data[loop_id].uv[:]
                if not original: uv=(.52,.4)
                if v.index not in vertex_skin:
                    all_influences=sorted(((skin[obj.vertex_groups[g.group].name],g.weight) for g in v.groups
                                   if obj.vertex_groups[g.group].name in skin and g.weight>1e-7),key=lambda p:-p[1])
                    assert all_influences and abs(sum(w for _,w in all_influences)-1)<.0001, (obj.name,v.index,all_influences)
                    loss=sum(w for _,w in all_influences[4:]);skin_loss=max(skin_loss,loss)
                    # Bound the error for a 60-degree rotation of each original joint and its descendants.
                    kept,error=four_joint_skin(all_influences,p)
                    skin_pose_error=max(skin_pose_error,error)
                    assert error<.005, ('Native four-joint skin changes articulation too far',obj.name,v.index,error)
                    ids=list(kept);ws=list(kept.values())
                    ids += [0]*(4-len(ids));ws += [0.]*(4-len(ws))
                    vertex_skin[v.index]=(ids,quantize(ws))
                ids,weights=vertex_skin[v.index]
                native_p=(p.x,p.z,-p.y)
                native_n=(n.x,n.z,-n.y,0.)
                native_t=(tangent.x,tangent.z,-tangent.y,loop.bitangent_sign)
                lane=(tuple(native_p),tuple(native_n),tuple(native_t),tuple(uv),tuple(ids),tuple(weights))
                unique=(key,loop.vertex_index,tuple(np.float16(native_n)),tuple(np.float16(native_t)),tuple(np.float32(uv)),obj.name)
                if unique not in dedup:
                    dedup[unique]=len(group['vertices']); group['vertices'].append(lane)
                indices.append(dedup[unique])
        reports.append(dict(name=obj.name,vertices=len(mesh.vertices),triangles=len(mesh.loop_triangles)))
        evaluated.to_mesh_clear()
        if decimate: obj.modifiers.remove(decimate)
        deps.update()
    output=[]
    assert len(groups)==5
    for ordinal,group in enumerate(groups.values()):
        if lod:group['name']=group['name'].removesuffix('_shape')+f'_lod{lod}_shape'
        assert group['name'].removesuffix('_shape') in {b['name'] for b in meta['bones']}
        entries=group.pop('vertices')
        position,normal,tangent,uv,joints,weights=zip(*entries)
        triangles=[]; parts=[]
        for name,indices in group['materials'].items():
            parts.append(dict(material=name,start=len(triangles),count=len(indices)))
            triangles.extend(indices)
        assert len(entries)<65536 and len(triangles)%3==0
        dest=OUT/f'lod{lod}-mesh{ordinal}.npz'
        np.savez(dest,position=np.asarray(position,dtype='<f4'),normal=np.asarray(normal,dtype='<f2'),
                 tangent=np.asarray(tangent,dtype='<f2'),uv=np.asarray(uv,dtype='<f4'),
                 joints=np.asarray(joints,dtype='u1'),weights=np.asarray(weights,dtype='<u2'),
                 indices=np.asarray(triangles,dtype='<u2'))
        output.append(dict(name=group['name'],file=dest.name,parts=parts,vertices=len(entries),triangles=len(triangles)//3))
    all_lods.append(dict(lod=lod,meshes=output,source_objects=reports))
    print(json.dumps(dict(lod=lod,meshes=len(output),vertices=sum(m['vertices'] for m in output),
                         triangles=sum(m['triangles'] for m in output))),flush=True)
assert sha256(SOURCE.read_bytes()).hexdigest()==source_hash
assert {'mega_white','mega_gold','mega_ribbon','mega_ink'}<=set(palette)
assert min(palette['mega_white']['color'][:3])>.3 and palette['mega_white']['metallic']<.5
assert palette['mega_gold']['metallic']>.5
(OUT/'meshes.json').write_text(json.dumps(dict(lods=all_lods,accessory_palette=palette,bag_lod_errors=errors,
    geometry_in_native_rig_coordinates=True,scale_baked=False,model_scale=1.25,
    native_skin_joints=107,maximum_four_joint_pruning_weight=skin_loss,
    native_face_topology=face_report,
    maximum_single_joint_60_degree_skin_error_m=skin_pose_error,
    single_joint_rotation_error_limit_m=.005,
    original_blend_unchanged=True),indent=2)+'\n')
