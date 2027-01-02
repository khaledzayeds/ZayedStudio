"""Straight withdrawal estimates from projected triangle pairs, in mm.

For +Z withdrawal, if any point of A starts below B at a common XY,
the surfaces can meet during the move. Compare triangle height bounds
conservatively. Facet approximation is not a manufacturing clearance test.
"""
from functools import lru_cache
import numpy as np
import shapely as sh

EPS=1e-7
DIRECTIONS=('+Z','−Z','+X','−X','+Y','−Y')

def triangles(shape):
    points,faces=shape.copy().tessellate(.025)
    if not faces:raise ValueError('Empty surface mesh')
    mesh=np.asarray(points,dtype=float)[np.asarray(faces)]
    if mesh.shape[1:]!=(3,3) or not np.isfinite(mesh).all():
        raise ValueError('Invalid surface mesh')
    return mesh

def project(mesh,axis):
    xy=np.delete(mesh,axis,axis=2)
    u,v=xy[:,1]-xy[:,0],xy[:,2]-xy[:,0]
    mask=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])>1e-12
    if not mask.any():raise ValueError('No projected surface')
    h=mesh[mask,:,axis]
    xy=xy[mask]
    return xy,h.min(1),h.max(1),sh.STRtree(sh.polygons(xy))

def overlaps(a,b):
    # Separating axes of the two triangles. Shared edges allow sliding.
    inside=np.ones(len(a),bool)
    for x,y in ((a,b),(b,a)):
        for i in range(3):
            edge=x[:,i-1]-x[:,i]
            normal=np.stack((-edge[:,1],edge[:,0]),axis=1)
            p=np.einsum('ijk,ik->ij',x,normal)
            q=np.einsum('ijk,ik->ij',y,normal)
            inside &= (np.minimum(p.max(1),q.max(1))-np.maximum(p.min(1),q.min(1))
                       > EPS*np.linalg.norm(edge,axis=1))
            if not inside.any():return False
    return inside.any()

def blocked(a,b):
    xy,low,_,_=a
    other,_,high,tree=b
    for start in range(0,len(xy),128):
        i,j=tree.query(sh.polygons(xy[start:start+128]))
        i+=start
        possible=low[i]+EPS<high[j]
        if possible.any() and overlaps(xy[i[possible]],other[j[possible]]):return True
    return False

def refine(parts,conflicts=None):
    meshes={}
    bounds={}
    for name,shape in parts.items():
        meshes[name]=m=triangles(shape)
        bounds[name]=(m.min((0,1)),m.max((0,1)))
        yield None

    @lru_cache(None)
    def projection(name,axis):return project(meshes[name],axis)

    @lru_cache(None)
    def obstruction(a,b,axis):
        lo,hi=bounds[a]
        low,high=bounds[b]
        if lo[axis]+EPS>=high[axis]:return False
        for j in range(3):
            if j!=axis and (lo[j]+EPS>=high[j] or low[j]+EPS>=hi[j]):return False
        return blocked(projection(a,axis),projection(b,axis))

    if conflicts is None:conflicts={}
    left=list(parts)
    removed=[]
    while left:
        conflicts.clear()
        for a in reversed(left):
            for direction in DIRECTIONS:
                idx='XYZ'.index(direction[1])
                for b in left:
                    if a==b:continue
                    yield None
                    pair=(a,b) if direction[0]=='+' else (b,a)
                    if obstruction(*pair,idx):
                        conflicts[a,direction]=b
                        break
                else:
                    removed.append((a,direction))
                    left.remove(a)
                    break
            else:continue
            break
        else:break
    yield [(name,'?') for name in left]+removed[::-1]
