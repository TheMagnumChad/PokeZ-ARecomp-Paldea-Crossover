"""Keep the original carrying mouth and shape a full cloth load behind it."""
import json
import bpy
import bmesh
import numpy as np


def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)


def pouch_front(z):
    t=np.clip(z/.30,0,1); a=1-t
    lower=.20*a**3+3*.12*a*a*t+3*.02*a*t*t+.02*t**3
    t=np.clip((z-.30)/.34,0,1); a=1-t
    upper=.02*a**3+3*.02*a*a*t+3*.30*a*t*t+.38*t**3
    return np.where(z<.30,lower,upper)


def restore_sack(obj,rig,root):
    raw=np.load(root/'blender-input/mesh-4.npz')
    meta=json.loads((root/'blender-input/native-authoring.json').read_text())
    original=raw['position'].astype(float)
    hip=(raw['weights']*(raw['joints']==89)).sum(axis=1)
    root_influence=hip
    load=smooth((-.08-original[:,2])/.18)
    core=(original[:,2]<-.22)&(root_influence<=.05)
    assert core.sum()>40
    low,high=original[core].min(axis=0),original[core].max(axis=0)
    midpoint=(low+high)*.5; half=(high-low)*.5
    assert np.all(half>.025)
    target=np.array((.48,.34,-.52))+(original-midpoint)/half*np.array((.32,.37,.32))
    shift=np.array((.035,-.020,.025))
    p=original+(target-original)*load[:,None]+shift*(1-load[:,None])
    probe=np.linspace(-.26,-.08,1001)
    ramp=np.clip((-.08-probe)/.18,0,1)
    target_depth=-.52+(probe-midpoint[2])/half[2]*.32
    depth_derivative=1+smooth(ramp)*(.32/half[2]-1)-6*ramp*(1-ramp)/.18*(target_depth-probe-shift[2])
    assert np.min(depth_derivative)>0, 'The enlargement must not fold back through the carrying neck'
    native_neck=(original[:,2]>-.08)&(root_influence<1e-7)
    assert native_neck.any() and np.max(np.linalg.norm(p[native_neck]-original[native_neck]-shift,axis=1))<1e-7
    print('NATIVE_SACK_RESTORE '+json.dumps(dict(source_vertices=len(original),native_neck_vertices=int(native_neck.sum()),core_bounds=[low.tolist(),high.tolist()])),flush=True)
    materials=list(obj.data.materials)
    mesh=bpy.data.meshes.new('Original Delibird sack | native neck and enlarged load')
    mesh.from_pydata(np.column_stack((p[:,0],-p[:,2],p[:,1])).tolist(),[],raw['triangles'].tolist())
    mesh.update()
    assert not mesh.validate()
    for material in materials:
        mesh.materials.append(material)
    uv=mesh.uv_layers.new(name='Original Delibird UV')
    for poly in mesh.polygons:
        poly.use_smooth=True
        for loop in poly.loop_indices:
            uv.data[loop].uv=raw['uv'][mesh.loops[loop].vertex_index]
    source_norm=np.column_stack((raw['normal'][:,0],-raw['normal'][:,2],raw['normal'][:,1]))
    mesh.normals_split_custom_set_from_vertices(source_norm.tolist())
    for name,data in [('Native sack load',load),('Original sack depth',original[:,2])]:
        attr=mesh.attributes.new(name=name,type='FLOAT',domain='POINT'); attr.data.foreach_set('value',data)
    attr=mesh.attributes.new(name='Original sack normals',type='FLOAT_VECTOR',domain='POINT')
    attr.data.foreach_set('vector',source_norm.ravel())
    attr=mesh.attributes.new(name='Old tail attachment',type='FLOAT',domain='POINT')
    attr.data.foreach_set('value',root_influence)
    crease=mesh.attributes.new(name='crease_edge',type='FLOAT',domain='EDGE')
    for edge in mesh.edges:
        crease.data[edge.index].value=float(smooth((min(original[list(edge.vertices),2])+.08)/.105))
    obj.data=mesh
    obj.vertex_groups.clear()
    skin={b['skin_id']:b['name'] for b in meta['bones'] if b['skin_id']>=0}
    for index in range(107):
        obj.vertex_groups.new(name=skin[index])
    for index,(joints,weights) in enumerate(zip(raw['joints'],raw['weights'])):
        for joint,weight in zip(joints,weights):
            if weight>1e-7:
                obj.vertex_groups[int(joint)].add([index],float(weight),'REPLACE')
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
    weld=obj.modifiers.new('Join original native UV seams','WELD'); weld.merge_threshold=1e-7
    while list(obj.modifiers).index(weld)>0:
        bpy.ops.object.modifier_move_up(modifier=weld.name)
    bpy.ops.object.modifier_apply(modifier=weld.name)
    bm=bmesh.new(); bm.from_mesh(obj.data)
    deform=bm.verts.layers.deform.active
    attachment=bm.verts.layers.float['Old tail attachment']
    remove={v for v in bm.verts if v[attachment]>.05}
    assert remove
    rim={other for vertex in remove for edge in vertex.link_edges for other in edge.verts if other not in remove}
    removed_root_vertices=len(remove)
    bmesh.ops.delete(bm,geom=list(remove),context='VERTS')
    root_edges=[e for e in bm.edges if e.is_boundary and all(v in rim for v in e.verts)]
    assert root_edges, 'Close the removal at the native pouch surface'
    if root_edges:
        patch=bmesh.ops.holes_fill(bm,edges=root_edges,sides=0)
        for face in patch['faces']:
            face.smooth=True
    root_edge_count=len(root_edges)
    patch_center=np.mean([v.co[:] for v in rim if v.is_valid],axis=0)
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm,geom=loose,context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for vertex in bm.verts:
        weights=vertex[deform]
        root_weight=weights.get(89,0)
        if root_weight:
            del weights[89]
            weights[91]=weights.get(91,0)+root_weight
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    rounded=obj.modifiers.new('Smooth enlarged native sack body','SUBSURF')
    rounded.levels=3; rounded.render_levels=3; rounded.use_custom_normals=True
    while list(obj.modifiers).index(rounded)>0:
        bpy.ops.object.modifier_move_up(modifier=rounded.name)
    bpy.ops.object.modifier_apply(modifier=rounded.name)
    mesh=obj.data; mesh.update()
    points=np.array([v.co[:] for v in mesh.vertices])
    weight=np.array([v.value for v in mesh.attributes['Native sack load'].data])
    depth=np.array([v.value for v in mesh.attributes['Original sack depth'].data])
    pull=np.array((-.020,-.140,-.070))
    close_weight=smooth((points[:,1]+.05)/.35)
    held=points[:,1]<=-.05
    untouched=points[held].copy()
    points+=close_weight[:,None]*pull
    assert 1-abs(pull[1])*1.5/.35>0, 'Shorten the joining cloth without reversing its surface'
    patch_center+=pull*float(smooth((patch_center[1]+.05)/.35))
    bulk_center=np.array((.46,.38,.27))
    bulk_radii=np.array((.32,.32,.37))
    radial=(points-bulk_center)/bulk_radii
    bulk_radius=np.linalg.norm(radial,axis=1)
    front=smooth((.56-points[:,1])/.20)*smooth((weight-.15)/.50)
    filling=radial*(np.maximum(.985-bulk_radius,0)/np.maximum(bulk_radius,1e-8)*front)[:,None]*bulk_radii
    assert np.linalg.norm(filling,axis=1).max()>.015, 'Round out the inherited flat attachment and hollow'
    points+=filling
    junction=pouch_front(np.array((.30-1e-5,.30,.30+1e-5)))
    assert np.max(abs(junction-.02))<1e-7, 'Join the upper and lower shoulder curves with a smooth tangent'
    front_y=pouch_front(points[:,2])
    across=np.clip((points[:,0]-.46)/.34,-1,1)
    rounded_front=front_y+(.38-front_y)*(1-np.sqrt(np.maximum(0,1-across*across)))
    front_weight=smooth((weight-.05)/.45)*smooth((.38-points[:,1])/.14)
    difference=rounded_front-points[:,1]
    shoulder=smooth((points[:,2]-.30)/.04)*(1-smooth((points[:,2]-.52)/.10))*(1-smooth((abs(across)-.55)/.20))
    profile_delta=(np.minimum(difference,0)+np.maximum(difference,0)*shoulder)*front_weight*.85
    assert profile_delta.min()<-.035, 'Replace the flat front with the drawn grip-to-floor curve'
    points[:,1]+=profile_delta
    edges=np.array([edge.vertices[:] for edge in mesh.edges])
    degree=np.bincount(edges.ravel(),minlength=len(points))
    assert np.all(degree>0)
    fair=smooth((weight-.02)/.25)*(1-smooth((weight-.75)/.25))
    for _ in range(32):
        neighbors=np.zeros_like(points)
        np.add.at(neighbors,edges[:,0],points[edges[:,1]])
        np.add.at(neighbors,edges[:,1],points[edges[:,0]])
        points+=(neighbors/degree[:,None]-points)*(.6*fair)[:,None]
    assert np.array_equal(points[held],untouched)
    mesh.vertices.foreach_set('co',points.ravel()); mesh.update()
    normals=np.array([v.normal[:] for v in mesh.vertices])
    cloth_t=np.clip((-.08-depth)/max(.10,-low[2]-.08),0,1)
    fold_center_x=.27+.19*smooth(cloth_t/.65)
    fold_center_z=.342-.072*smooth(cloth_t/.65)
    theta=np.arctan2((points[:,2]-fold_center_z)/.37,(points[:,0]-fold_center_x)/.32)
    radius=np.hypot((points[:,2]-fold_center_z)/.37,(points[:,0]-fold_center_x)/.32)
    gather=smooth((weight-.40)/.45)*smooth((radius-.35)/.35)*(1-smooth((cloth_t-.70)/.25))
    displacement=np.zeros(len(points))
    def fold(d,w):
        return -np.exp(-(d/w)**2)+.45*np.exp(-((d-1.7*w)/w)**2)+.25*np.exp(-((d+1.8*w)/w)**2)
    for angle,slant,amplitude in [(-.85,.3,.022),(.10,-.65,.027),(.82,.25,.025),(1.65,-.42,.023),(2.55,.3,.019)]:
        path=angle+slant*(cloth_t-.25)+.12*np.sin(5*cloth_t+angle)
        delta=np.arctan2(np.sin(theta-path),np.cos(theta-path))
        displacement+=amplitude*gather*fold(delta,.12+.12*cloth_t)
    base=smooth((weight-.45)/.45)
    height=points[:,2]+.018
    displacement+=.016*base*fold(height-(.075+.020*np.sin(7*cloth_t+theta)),.018)
    displacement+=.010*base*fold(height-(.130+.020*np.sin(8*cloth_t+theta)),.021)
    displacement-=.020*base*np.exp(-((cloth_t-.65)/.20)**2)*np.maximum(np.sin(theta),0)**3
    sculpted=points+normals*displacement[:,None]
    sculpted[:,2]-=.018*smooth(weight/.7)
    settle=max(0,float(sculpted[:,2].min())+.05)
    sculpted[:,2]-=settle*weight
    assert np.array_equal(sculpted[held],untouched)
    mesh.vertices.foreach_set('co',sculpted.ravel()); mesh.update()
    mesh.normals_split_custom_set_from_vertices([(0,0,0)]*len(mesh.vertices))
    automatic=np.array([v.normal[:] for v in mesh.vertices])
    authored=np.array([v.vector[:] for v in mesh.attributes['Original sack normals'].data])
    blend=np.maximum(smooth(weight/.20),smooth(close_weight/.10))
    final_normals=authored*(1-blend[:,None])+automatic*blend[:,None]
    lengths=np.linalg.norm(final_normals,axis=1)
    assert np.all(lengths>1e-8)
    final_normals/=lengths[:,None]
    assert np.isfinite(final_normals).all()
    mesh.normals_split_custom_set_from_vertices(final_normals.tolist())
    attr=mesh.attributes.new(name='Mega cloth length',type='FLOAT',domain='POINT')
    attr.data.foreach_set('value',cloth_t)
    for vertex in mesh.vertices:
        weights=sorted([(g.group,g.weight) for g in vertex.groups if g.weight>1e-8],key=lambda g:g[1],reverse=True)[:4]
        total=sum(w for _,w in weights)
        assert total>0
        if len(vertex.groups)>4 or abs(total-1)>1e-6:
            for group in list(vertex.groups):
                obj.vertex_groups[group.group].remove([vertex.index])
            for group,w in weights:
                obj.vertex_groups[group].add([vertex.index],w/total,'REPLACE')
    assert np.isfinite(sculpted).all() and all(len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<2e-5 for v in mesh.vertices)
    bpy.context.view_layer.update()
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); finished=evaluated.to_mesh()
    contact=np.array([v.co[:] for v in finished.vertices if abs(v.co.z+.018)<1e-6])
    assert len(contact)>10
    span=np.ptp(contact,axis=0)
    assert span[0]>.20 and span[1]>.20
    evaluated.to_mesh_clear()
    return dict(original_native_sack_mesh_restored=True,native_neck_control_vertices=int(native_neck.sum()),
                native_neck_shape_preserved=False,native_carrying_mouth_preserved=True,neck_translation_native_m=shift.tolist(),
                pouch_shift_world_m=pull.tolist(),held_surface_vertices=int(held.sum()),
                pouch_load_lowered_m=.07,
                maximum_front_fullness_correction_m=float(np.linalg.norm(filling,axis=1).max()),
                maximum_front_profile_correction_m=float(abs(profile_delta).max()),
                maximum_shoulder_recession_m=float(profile_delta.max()),
                front_profile_lower_y=[.20,.12,.02,.02],front_profile_upper_y=[.02,.02,.30,.38],
                enlargement_depth_derivative_min=float(depth_derivative.min()),
                old_tail_root_removed_vertices=removed_root_vertices,old_tail_root_capped_edges=root_edge_count,
                attachment_patch_center_world=patch_center.tolist(),bulk_settle_m=settle,
                flat_contact_span_m=span.tolist(),sack_vertices=len(mesh.vertices))
