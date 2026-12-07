"""Geometry checks shared by the private Delibird authoring passes."""
import numpy as np


def close_uv_seams(before,after):
    _,groups=np.unique(np.round(before,6),axis=0,return_inverse=True)
    total=np.zeros((groups.max()+1,3))
    np.add.at(total,groups,after-before)
    return before+total[groups]/np.bincount(groups)[groups,None]


def transported_normals(before,after,tri,native):
    def geometric(position):
        result=np.zeros_like(position,dtype=float)
        faces=np.cross(position[tri[:,1]]-position[tri[:,0]],position[tri[:,2]]-position[tri[:,0]])
        for corner in range(3):
            np.add.at(result,tri[:,corner],faces)
        norm=np.linalg.norm(result,axis=1)
        good=norm>1e-10
        result[good]/=norm[good,None]
        result[~good]=native[~good]
        return result
    a,b=geometric(before),geometric(after)
    v=np.cross(a,b)
    c=np.clip((a*b).sum(axis=1),-1,1)
    # The shortest arc is ambiguous only when the normals are antiparallel.
    assert c.min()>-1+1e-6, 'Normal transport is ambiguous at a 180-degree turn'
    result=native+np.cross(v,native)+np.cross(v,np.cross(v,native))/(1+c[:,None])
    result/=np.linalg.norm(result,axis=1)[:,None]
    assert np.isfinite(result).all()
    changed=np.linalg.norm(before-after,axis=1)>=1e-8
    affected=changed.copy()
    for corner in range(3):
        np.logical_or.at(affected,tri[:,corner],changed[tri].any(axis=1))
    assert np.max(np.linalg.norm(result[~affected]-native[~affected],axis=1),initial=0)<.01
    return result


def self_test():
    before=np.array(((0.,0.,0.),(1.,0.,0.),(0.,1.,0.)))
    triangles=np.array(((0,1,2),))
    normals=np.tile((0.,0.,1.),(3,1))
    for degrees in (135,176,179.9):
        angle=np.deg2rad(degrees)
        rotation=np.array(((1.,0.,0.),(0.,np.cos(angle),-np.sin(angle)),(0.,np.sin(angle),np.cos(angle))))
        after=before@rotation.T
        assert np.allclose(transported_normals(before,after,triangles,normals),normals@rotation.T)
    assert np.allclose(transported_normals(before,before,triangles,normals),normals)
    duplicate=np.array(((0.,0.,0.),(0.,0.,0.),(1.,0.,0.)))
    moved=duplicate+np.array(((0.,1.,0.),(0.,3.,0.),(0.,0.,0.)))
    closed=close_uv_seams(duplicate,moved)
    assert np.array_equal(closed[0],closed[1]) and closed[0,1]==2


if __name__=='__main__':
    self_test()
    print('Delibird seam and sharp-turn normal-transport checks passed')
