"""Join the native carrying opening to a continuous cloth pouch."""
import json
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix


def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)


def restore_sack(obj,rig,root,grip,hand_tree):
    raw=np.load(root/'blender-input/mesh-4.npz')
    meta=json.loads((root/'blender-input/native-authoring.json').read_text())
    native=raw['position'].astype(float)
    original=np.column_stack((native[:,0],-native[:,2],native[:,1]))
    original_normal=np.column_stack((raw['normal'][:,0],-raw['normal'][:,2],raw['normal'][:,1]))
    raw_cut=.020
    crossings=[]
    edges={tuple(sorted(pair)) for tri in raw['triangles'] for pair in ((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0]))}
    for a,b in edges:
        pa,pb=original[a],original[b]
        if (pa[1]-raw_cut)*(pb[1]-raw_cut)<0:
            t=(raw_cut-pa[1])/(pb[1]-pa[1])
            crossings.append(pa+(pb-pa)*t)
    assert len(crossings)>6
    highest=max(p[2] for p in crossings)
    top=Vector(np.mean([p for p in crossings if abs(p[2]-highest)<1e-6],axis=0).tolist())
    support=-hand_tree.find_nearest(Vector(grip))[1]
    if support.z<0:
        support=-support
    translation=Vector(grip)-top
    transform=Matrix.Translation(translation)
    source=original+np.array(translation)
    normal=original_normal.copy()
    shift=np.array((translation.x,translation.z,-translation.y))
    plane_co=transform@Vector((0,raw_cut,0)); plane_no=Vector((0,1,0))
    materials=list(obj.data.materials)
    mesh=bpy.data.meshes.new('Native opening | continuous cloth pouch')
    mesh.from_pydata(source.tolist(),[],raw['triangles'].tolist()); mesh.update()
    for material in materials:
        mesh.materials.append(material)
    uv=mesh.uv_layers.new(name='Native opening and cloth UV')
    for face in mesh.polygons:
        face.use_smooth=True
        for loop in face.loop_indices:
            uv.data[loop].uv=raw['uv'][mesh.loops[loop].vertex_index]
    attr=mesh.attributes.new(name='Native opening normals',type='FLOAT_VECTOR',domain='POINT')
    attr.data.foreach_set('vector',normal.ravel())
    mask=1-smooth((original[:,1]-(raw_cut-.070))/.055)
    attr=mesh.attributes.new(name='Native opening shading',type='FLOAT',domain='POINT')
    attr.data.foreach_set('value',mask)
    mesh.attributes.new(name='Mega cloth length',type='FLOAT',domain='POINT')
    crease=mesh.attributes.new(name='crease_edge',type='FLOAT',domain='EDGE')
    for edge in mesh.edges:
        crease.data[edge.index].value=float(1-smooth((max(original[list(edge.vertices),1])-(raw_cut-.04))/.04))
    obj.data=mesh; obj.vertex_groups.clear()
    skin={b['skin_id']:b['name'] for b in meta['bones'] if b['skin_id']>=0}
    for i in range(107):
        obj.vertex_groups.new(name=skin[i])
    for i,(joints,weights) in enumerate(zip(raw['joints'],raw['weights'])):
        for joint,weight in zip(joints,weights):
            if weight>1e-7:
                obj.vertex_groups[int(joint)].add([i],float(weight),'REPLACE')
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
    weld=obj.modifiers.new('Weld native opening seams','WELD'); weld.merge_threshold=1e-7
    while list(obj.modifiers).index(weld)>0:
        bpy.ops.object.modifier_move_up(modifier=weld.name)
    bpy.ops.object.modifier_apply(modifier=weld.name)
    bm=bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-7,
                           plane_co=plane_co,plane_no=plane_no,clear_outer=True)
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm,geom=loose,context='VERTS')
    assert max(plane_no.dot(v.co-plane_co) for v in bm.verts)<=2e-6

    def cut_loops():
        remaining={e for e in bm.edges if e.is_boundary and all(abs(plane_no.dot(v.co-plane_co))<2e-6 for v in e.verts)}
        loops=[]
        while remaining:
            edge=next(iter(remaining)); start=edge.verts[0]; current=start; ring=[]
            while True:
                ring.append(current)
                linked=[e for e in current.link_edges if e in remaining]
                assert linked, 'The graft boundary must be a closed ring'
                edge=linked[0]; remaining.remove(edge); current=edge.other_vert(current)
                if current==start:
                    break
            loops.append(ring)
        return loops

    def ring_area(ring):
        return abs(sum(a.co.x*b.co.z-b.co.x*a.co.z for a,b in zip(ring,ring[1:]+ring[:1])))*.5

    loops=cut_loops(); assert loops
    ring=max(loops,key=ring_area)
    for inner in loops:
        if inner is not ring:
            edges=[bm.edges.get((a,b)) for a,b in zip(inner,inner[1:]+inner[:1])]
            for face in bmesh.ops.holes_fill(bm,edges=edges,sides=0)['faces']:
                face.smooth=True
    while len(ring)<32:
        edges=[bm.edges.get((a,b)) for a,b in zip(ring,ring[1:]+ring[:1])]
        bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=False)
        ring=max(cut_loops(),key=ring_area)
    count=len(ring)
    center=np.mean([v.co[:] for v in ring],axis=0)
    cut_y=float(center[1])
    offsets=np.array([v.co[:] for v in ring])-center
    rx=max(.015,float(np.ptp(offsets[:,0])*.5)); rz=max(.015,float(np.ptp(offsets[:,2])*.5))
    lengths=np.linalg.norm(np.roll(offsets,-1,axis=0)-offsets,axis=1)
    arc=np.concatenate(([0.],np.cumsum(lengths[:-1])))/lengths.sum()
    signed=sum(a.co.x*b.co.z-b.co.x*a.co.z for a,b in zip(ring,ring[1:]+ring[:1]))
    angles=np.arctan2(offsets[0,2]/rz,offsets[0,0]/rx)+np.sign(signed)*2*np.pi*arc
    deform=bm.verts.layers.deform.active; assert deform is not None
    source_skin=[dict(v[deform]) for v in ring]
    cloth=bm.verts.layers.float['Mega cloth length']
    native_shading=bm.verts.layers.float['Native opening shading']
    uv_layer=bm.loops.layers.uv.active
    native_vertices=len(bm.verts)
    body_z=min(.27,float(center[2]-.025))
    profiles=[(.025,rx*1.12,rz*1.12),(.060,.082,.085),(.115,.15,.18),
              (.195,.235,.29),(.295,.30,.345),(.395,.325,.36),(.495,.315,.335),
              (.595,.27,.28),(.680,.21,.23),(.735,.14,.15),(.755,.09,.10),(.767,.035,.04)]
    stations=[(cut_y+distance/.770*(.765-cut_y),rx,rz) for distance,rx,rz in profiles]
    joined=ring; first_join_edges=[bm.edges.get((a,b)) for a,b in zip(ring,ring[1:]+ring[:1])]
    edge_crease=bm.edges.layers.float.get('crease_edge')
    if edge_crease is not None:
        for edge in first_join_edges:
            edge[edge_crease]=0.
    for y,radius_x,radius_z in stations:
        t=(y-cut_y)/(.765-cut_y)
        blend=float(smooth((y-cut_y)/.27))
        cx=float(center[0]+(.46-center[0])*smooth((y-cut_y)/.18))
        cz=float(center[2]+(body_z-center[2])*blend-.015*smooth((y-.55)/.20))
        shape_blend=float(smooth((y-cut_y)/.060))
        next_ring=[]
        for i,angle in enumerate(angles):
            ellipse=np.array((radius_x*np.cos(angle),0,radius_z*np.sin(angle)))
            inherited=offsets[i]*np.array((radius_x/rx,1,radius_z/rz))
            offset=inherited*(1-shape_blend)+ellipse*shape_blend
            gather=float(smooth((y-cut_y)/.12)*(1-smooth((y-.25)/.30)))
            crease_depth=0.
            for phase,depth in [(-2.4,.012),(-.65,.016),(.55,.014),(2.0,.012)]:
                delta=np.arctan2(np.sin(angle-phase-.35*t),np.cos(angle-phase-.35*t))
                width=.20+.16*t
                crease_depth+=depth*gather*(-np.exp(-(delta/width)**2)+.40*np.exp(-((delta-1.7*width)/width)**2))
            offset+=np.array((np.cos(angle),0,np.sin(angle)))*crease_depth
            vertex=bm.verts.new(Vector((cx+offset[0],y+offset[1],cz+offset[2])))
            vertex[cloth]=t; vertex[native_shading]=0.
            mix=float(smooth((y-cut_y)/.16))
            weights={joint:weight*(1-mix) for joint,weight in source_skin[i].items()}
            weights[91]=weights.get(91,0)+mix
            for joint,weight in weights.items():
                if weight>1e-8:
                    vertex[deform][joint]=weight
            next_ring.append(vertex)
        for i in range(count):
            j=(i+1)%count
            face=bm.faces.new((joined[i],joined[j],next_ring[j],next_ring[i])); face.smooth=True
            for loop,u,v in zip(face.loops,(i/count,(i+1)/count,(i+1)/count,i/count),
                                (max(0,joined[i][cloth]),max(0,joined[j][cloth]),t,t)):
                loop[uv_layer].uv=(.02+.20*u,.74+.22*v)
        joined=next_ring
    end=bm.verts.new(Vector((.46,.765,body_z-.015))); end[cloth]=1.; end[deform][91]=1.
    last_t=(stations[-1][0]-cut_y)/(.765-cut_y)
    for i in range(count):
        face=bm.faces.new((joined[i],joined[(i+1)%count],end)); face.smooth=True
        for loop,u,v in zip(face.loops,(i/count,(i+1)/count,(i+.5)/count),(last_t,last_t,1.)):
            loop[uv_layer].uv=(.02+.20*u,.74+.22*v)
    assert all(len(edge.link_faces)==2 for edge in first_join_edges), 'Share vertices across the complete neck-to-pouch join'
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    assert bm.calc_volume(signed=True)>0
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    assert not obj.data.validate()
    rounded=obj.modifiers.new('Continuous cloth shoulder subdivision','SUBSURF')
    rounded.levels=3; rounded.render_levels=3; rounded.use_custom_normals=False
    while list(obj.modifiers).index(rounded)>0:
        bpy.ops.object.modifier_move_up(modifier=rounded.name)
    bpy.ops.object.modifier_apply(modifier=rounded.name)
    mesh=obj.data; mesh.update()
    points=np.array([v.co[:] for v in mesh.vertices]); normals=np.array([v.normal[:] for v in mesh.vertices])
    t=np.array([v.value for v in mesh.attributes['Mega cloth length'].data])
    mask=np.array([v.value for v in mesh.attributes['Native opening shading'].data])
    seating=1-smooth(t/.24)
    adjustments=[]
    for point,weight in zip(points,seating):
        if weight>.25:
            hit,_,_,_=hand_tree.ray_cast(Vector((float(point[0]),float(point[1]),float(grip.z-.25))),Vector((0,0,1)),.5)
            if hit is not None:
                adjustments.append((hit.z-point[2]-.0007)/weight)
    assert adjustments
    vertical_seating=float(min(adjustments))
    assert abs(vertical_seating)<.025, 'Seat the native neck under the flipper without changing its orientation'
    points[:,2]+=vertical_seating*seating
    translation.z+=vertical_seating; transform.translation=translation
    shift=np.array((translation.x,translation.z,-translation.y))
    center[2]+=vertical_seating
    mesh.vertices.foreach_set('co',points.ravel()); mesh.update()
    normals=np.array([v.normal[:] for v in mesh.vertices])
    base=smooth((t-.08)/.18)*(1-smooth((t-.92)/.08))
    def fold(d,w):
        return -np.exp(-(d/w)**2)+.4*np.exp(-((d-1.7*w)/w)**2)
    wrinkle=base*(.008*fold(points[:,2]-(.060+.010*np.sin(10*points[:,1])),.018)
                  +.005*fold(points[:,2]-(.110+.008*np.sin(14*points[:,1])),.022))
    points+=normals*wrinkle[:,None]
    mesh.vertices.foreach_set('co',points.ravel()); mesh.update()
    mesh.normals_split_custom_set_from_vertices([(0,0,0)]*len(mesh.vertices))
    auto=np.array([v.normal[:] for v in mesh.vertices])
    authored=np.array([v.vector[:] for v in mesh.attributes['Native opening normals'].data])
    shading=authored*mask[:,None]+auto*(1-mask[:,None]); norm=np.linalg.norm(shading,axis=1)
    assert np.all(norm>1e-8); shading/=norm[:,None]
    mesh.normals_split_custom_set_from_vertices(shading.tolist())
    for vertex in mesh.vertices:
        weights=sorted([(g.group,g.weight) for g in vertex.groups if g.weight>1e-8],key=lambda item:item[1],reverse=True)[:4]
        total=sum(w for _,w in weights); assert total>0
        for group in list(vertex.groups):
            obj.vertex_groups[group.group].remove([vertex.index])
        for joint,weight in weights:
            obj.vertex_groups[joint].add([vertex.index],weight/total,'REPLACE')
    assert np.isfinite(points).all() and np.isfinite(shading).all()
    assert all(len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<2e-5 for v in mesh.vertices)
    bpy.context.view_layer.update()
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); finished=evaluated.to_mesh()
    contact=np.array([v.co[:] for v in finished.vertices if abs(v.co.z+.018)<1e-6])
    assert len(contact)>10
    span=np.ptp(contact,axis=0); assert span[0]>.20 and span[1]>.20
    evaluated.to_mesh_clear()
    report=dict(original_native_sack_mesh_restored=False,native_carrying_mouth_preserved=True,
                native_neck_control_vertices=native_vertices,neck_translation_native_m=shift.tolist(),
                opening_transform_world=[list(row) for row in transform],
                native_opening_orientation_preserved=True,vertical_seating_m=vertical_seating,
                opening_anchor_displacement_world_m=list(Vector(grip)-top),
                fixed_flipper_grip_world=list(grip),fixed_flipper_support_normal=list(support),
                continuous_quad_join=True,join_ring_vertices=count,join_boundary_world=center.tolist(),
                join_radii_m=[rx,rz],attachment_patch_center_world=(center+np.array((.055,.085,-.025))).tolist(),
                flat_contact_span_m=span.tolist(),sack_vertices=len(mesh.vertices),
                pouch_shift_world_m=[-.02,stations[5][0]-.52,body_z-.34],pouch_load_lowered_m=.34-body_z)
    print('CONTINUOUS_CLOTH_POUCH '+json.dumps(report),flush=True)
    return report
