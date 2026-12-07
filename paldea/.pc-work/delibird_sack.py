"""Keep the native carried mouth and loft a closed load directly behind it."""
import numpy as np


def carried_sack(raw):
    p=raw['position'].astype(float)
    tri=raw['triangles']
    carried=(raw['weights']*np.isin(raw['joints'],[97,98])).sum(axis=1)
    fixed=(p[:,2]>.095)|(carried>.85)
    selected=tri[fixed[tri].any(axis=1)]
    _,first,remap=np.unique(np.round(p,6),axis=0,return_index=True,return_inverse=True)
    selected=remap[selected]
    selected=selected[np.array([len(set(t))==3 for t in selected])]
    selected_points=p[first][selected]
    area=np.cross(selected_points[:,1]-selected_points[:,0],selected_points[:,2]-selected_points[:,0])
    selected=selected[np.linalg.norm(area,axis=1)>1e-10]
    used=np.unique(selected)
    compact=np.full(len(first),-1,int); compact[used]=np.arange(len(used))
    selected=compact[selected]
    source=first[used]
    points=p[source].tolist()
    normals=raw['normal'][source].tolist()
    uv=raw['uv'][source].tolist()
    joints=raw['joints'][source].tolist()
    weights=raw['weights'][source].tolist()
    polygons=selected.tolist()
    edges={}
    for face in selected:
        for a,b in zip(face,np.roll(face,-1)):
            edge=tuple(sorted((int(a),int(b))))
            edges[edge]=edges.get(edge,0)+1
    adjacency={}
    for (a,b),count in edges.items():
        if count==1:
            adjacency.setdefault(a,[]).append(b)
            adjacency.setdefault(b,[]).append(a)
    assert adjacency and all(len(n)==2 for n in adjacency.values()), 'Native carried neck must have clean boundary loops'
    loops=[]
    unseen=set(adjacency)
    while unseen:
        start=min(unseen); loop=[start]; previous=-1; current=start
        while True:
            onward=next(v for v in adjacency[current] if v!=previous)
            if onward==start:
                break
            assert onward not in loop
            loop.append(onward); previous,current=current,onward
        unseen.difference_update(loop); loops.append(loop)
    boundary=min(loops,key=lambda loop:np.mean(np.array(points)[loop,2]))
    directed={(int(a),int(b)) for face in selected for a,b in zip(face,np.roll(face,-1)) if edges[tuple(sorted((int(a),int(b))))]==1}
    if (boundary[0],boundary[1]) not in directed:
        boundary=[boundary[0]]+boundary[:0:-1]
    ring=np.array(points)[boundary]
    center=ring.mean(axis=0)
    assert center[2]<.12 and len(boundary)>=5
    offsets=ring-center
    angle=np.unwrap(np.arctan2(offsets[:,1],offsets[:,0]))
    direction=1 if np.median(np.diff(angle))>0 else -1
    angles=angle[0]+direction*np.arange(len(boundary))*2*np.pi/len(boundary)
    native_count=len(points)
    prior=boundary
    knots=np.array((0,.10,.28,.46,.65,.83,.95,1))
    widths=np.array((0,.08,.26,.34,.34,.27,.14,0))
    heights=np.array((0,.09,.29,.38,.38,.30,.16,0))
    for t in np.linspace(0,1,33)[1:-1]:
        blend=np.clip(t/.22,0,1); blend=blend*blend*(3-2*blend)
        settle=np.clip(t/.30,0,1); settle=settle*settle*(3-2*settle)
        current_center=np.array((center[0]+(.50-center[0])*settle,center[1]+(.34-center[1])*settle,center[2]+(-.83-center[2])*t))
        rx=np.interp(t,knots,widths); ry=np.interp(t,knots,heights)
        ellipse=np.column_stack((rx*np.cos(angles),ry*np.sin(angles),np.zeros(len(angles))))
        radius_start=(1-min(t/.22,1))
        ring_points=current_center+(1-blend)*offsets*radius_start+blend*ellipse
        current=[]
        for i,point in enumerate(ring_points):
            current.append(len(points)); points.append(point.tolist())
            uv.append([i/len(boundary),float(t)])
            normals.append([float(np.cos(angles[i])),float(np.sin(angles[i])),0])
            load=float(np.clip(t/.25,0,1))
            joints.append([97,91,0,0]); weights.append([1-load,load,0,0])
        for i in range(len(boundary)):
            j=(i+1)%len(boundary)
            polygons.append([prior[i],current[i],current[j],prior[j]])
        prior=current
    tip=len(points); points.append([.50,.34,-.83])
    normals.append([0,0,-1]); uv.append([.5,1]); joints.append([91,0,0,0]); weights.append([1,0,0,0])
    for i in range(len(boundary)):
        polygons.append([prior[i],tip,prior[(i+1)%len(boundary)]])
    joined={}
    for face in polygons:
        for a,b in zip(face,np.roll(face,-1)):
            edge=tuple(sorted((int(a),int(b))))
            joined[edge]=joined.get(edge,0)+1
    assert max(joined.values())==2
    assert all(joined[tuple(sorted((a,b)))]==2 for a,b in zip(boundary,np.roll(boundary,-1))), 'Close every neck-to-load seam'
    triangles=[]
    for face in polygons:
        for i in range(1,len(face)-1):
            triangles.append((face[0],face[i],face[i+1]))
    points=np.array(points)
    triangles=np.array(triangles,int)
    area=np.cross(points[triangles[:,1]]-points[triangles[:,0]],points[triangles[:,2]]-points[triangles[:,0]])
    assert np.isfinite(points).all() and np.all(np.linalg.norm(area,axis=1)>1e-10)
    assert np.allclose(np.sum(weights,axis=1),1,atol=2e-5)
    assert points[native_count:,0].min()>0
    assert abs(points[native_count:,2].min()+.83)<1e-6
    return dict(position=points,normal=np.array(normals),uv=np.array(uv),joints=np.array(joints),weights=np.array(weights),
                triangles=triangles,polygons=polygons,native_count=native_count,fixed_mouth=p[fixed])
