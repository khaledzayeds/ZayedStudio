"""Transient viewport mesh for straight vector prisms. The B-rep remains authoritative."""
import math
import numpy as np

def mesh(polygon,frame,height):
    import shapely as sh
    # Use constrained edges so holes and concave boundary details survive.
    tris=sh.constrained_delaunay_triangles(polygon)
    xy=sh.get_coordinates(tris).reshape(-1,4,2)[:,:3]
    a,b,c=xy.transpose(1,0,2)
    cross=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1])
    if not math.isclose(float(abs(cross).sum())*.5,polygon.area,rel_tol=1e-8):
        raise ValueError('Triangulation differs from profile')
    # Construct both caps and the walls using shared, consistently wound indices.
    xy[cross<0]=xy[cross<0,::-1]
    coords,indices=np.unique(xy.reshape(-1,2),axis=0,return_inverse=True)
    n=len(coords)
    top=indices.reshape(-1,3)
    directed=np.vstack([top[:,[0,1]],top[:,[1,2]],top[:,[2,0]]])
    _,idx,counts=np.unique(np.sort(directed,axis=1),axis=0,return_index=True,return_counts=True)
    if np.any(counts>2):raise ValueError('Non-manifold boundary')
    i,j=directed[idx[counts==1]].T
    cells=np.vstack([top+n,top[:,::-1],np.column_stack((i,j,j+n)),np.column_stack((i,j+n,i+n))])
    if height<0:cells=cells[:,::-1]
    transform=np.array(frame.toMatrix().A).reshape(4,4)[:3]
    start=coords@transform[:,:2].T+transform[:,3]
    points=np.vstack([start,start+height*transform[:,2]])
    return points.tolist(),cells.tolist()

def current(o):
    proxy=getattr(o,'Proxy',None)
    if getattr(proxy,'prism',None) and o.Shape.isEqual(proxy.source):
        return proxy

def cached(o):
    proxy=current(o)
    if not proxy:return None
    if proxy.display is None:
        try:proxy.display=mesh(*proxy.prism)
        except (ValueError,AttributeError,RuntimeError):
            # Older runtimes without constrained triangulation use the CAD mesh.
            return None
    return proxy.display
