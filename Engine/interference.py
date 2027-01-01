"""Interference of visible rigid components, in document millimetres."""
from itertools import combinations
import FreeCAD as A
import Part
import panel_review as panels

Z=A.Vector(0,0,1)
def normal(frame):return frame.Rotation.multVec(Z)

def trim(spec,other):
    # Discard the portion completely outside the other panel's thickness.
    from shapely.geometry import Polygon
    poly,f,t=spec
    _,g,h=other
    n=normal(g)
    a,b,c=f.inverse().Rotation.multVec(n)
    length=(a*a+b*b)**.5
    offset=(f.Base-g.Base).dot(n)
    lo=(-offset-max(0,c*t)-.001)/length
    hi=(h-offset-min(0,c*t)+.001)/length
    radius=2*max(map(abs,poly.bounds))+1
    strip=Polygon([((a*x-b*y)/length,(b*x+a*y)/length)
                   for x,y in ((lo,-radius),(hi,-radius),(hi,radius),(lo,radius))])
    return poly.intersection(strip)

def compact(spec,poly):
    p,f,t=spec
    solids=[face.extrude(normal(f)*t) for face in panels.V.faces(poly,f).Faces]
    return Part.makeCompound(solids)

def spans(poly,frame,axis):
    # Extrusion does not change coordinates along the intersection of both planes.
    from shapely import get_parts
    direction=frame.inverse().Rotation.multVec(axis)
    offset=frame.Base.dot(axis)
    for part in get_parts(poly):
        if part.geom_type!='Polygon':raise ValueError('Use solid fallback')
        values=[offset+x*direction.x+y*direction.y for x,y in part.exterior.coords]
        yield min(values),max(values)

def overlap(a,b):
    if min(min(u,v)-max(x,y) for x,u,y,v in zip(a[0],a[1],b[0],b[1]))<=1e-7:
        return 0.
    first,second=a[2],b[2]
    if a[3] and b[3]:
        p,f,t=a[3]
        q,g,h=b[3]
        relative=f.inverse().multiply(g)
        if normal(relative).cross(Z).Length<1e-10:
            from shapely.affinity import affine_transform
            m=relative.toMatrix()
            z=relative.Base.z
            end=z+h*m.A33
            depth=min(t,max(z,end))-max(0,min(z,end))
            if depth<=1e-7:return 0.
            local=affine_transform(q,[m.A11,m.A12,m.A21,m.A22,m.A14,m.A24])
            return p.intersection(local).area*depth
        try:
            x=trim(a[3],b[3])
            if x.is_empty:return 0.
            y=trim(b[3],a[3])
            if y.is_empty:return 0.
            axis=normal(f).cross(normal(g))
            axis.normalize()
            left=list(spans(x,f,axis))
            right=list(spans(y,g,axis))
            if all(u<j-1e-6 or v<i-1e-6 for i,u in left for j,v in right):
                return 0.
            first,second=compact(a[3],x),compact(b[3],y)
        except Exception:
            first,second=a[2],b[2]
    common=first.common(second)
    if common.isNull() or not common.isValid():raise ValueError('Invalid intersection')
    return sum(abs(s.Volume) for s in common.Solids)

def components(objects):
    rows={}
    for o in objects:
        shape=o.Shape
        if not shape.Solids:continue
        if 'Invalid' in o.State:raise ValueError(o.Label)
        bb=shape.BoundBox
        spec=panels.panel(o)
        if spec and (len(shape.Solids)!=1 or abs(shape.Volume-spec[0].area*spec[2])>.0001):spec=None
        rows[o.Name]=((bb.XMin,bb.YMin,bb.ZMin),(bb.XMax,bb.YMax,bb.ZMax),shape,spec)
    return rows

def scan(rows):
    for left,right in combinations(rows,2):
        yield left,right,overlap(rows[left],rows[right])


class ScanCache:
    """Reuse exact pair results while the underlying located BReps are unchanged."""
    def __init__(self):
        self.rows={}
        self.results={}

    def run(self,objects):
        rows={}
        changed=set()
        for obj in objects:
            name=obj.Name
            old=self.rows.get(name)
            if old and 'Invalid' not in obj.State and old[2].isSame(obj.Shape):
                rows[name]=old
            else:
                changed.add(name)
                rows.update(components([obj]))
            yield None,None,0.
        results={}
        for pair in combinations(rows,2):
            a,b=pair
            if a not in changed and b not in changed and pair in self.results:
                volume=self.results[pair]
            else:
                volume=overlap(rows[a],rows[b])
            results[pair]=volume
            yield a,b,volume
        # Publish only complete scans. A stopped scan cannot poison the cache.
        self.rows,self.results=rows,results
