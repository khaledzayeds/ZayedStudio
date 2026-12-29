"""Build a preview from actual stock triangles, holes and bend-linked DXF coordinates."""
import math
import numpy as np
from Core.flex import Crease,Motion,refine_line,refine_mesh
import wood_bend as B
import living_hinge as H
import wood

def setup(seq):
    if not seq:raise ValueError('Add a wood bend first • أضف ثنية خشب أولاً')
    src=seq[-1].Source
    stock=B.local(src,B.frame(src))
    mid=stock.BoundBox.Center.z
    creases=[]
    for o in seq:
        B.validate(o)
        half,l,r,_=H.zone(o)
        c=o.Center.Value
        a=math.radians(B.normal(B.spec(o)))
        x,y=math.cos(a),math.sin(a)
        offset=sum(l+r)/4
        sign=-1 if o.SwapSide else 1
        creases.append(Crease(sign*x,sign*y,sign*c,o.BendAngle,2*half,(c*x-offset*y,c*y+offset*x)))
    return stock,mid,creases

def paths(seq,stock,creases,epsilon=.05):
    b=stock.BoundBox
    for o in seq:
        for path in H.paths(o):
            for z in [b.ZMax+epsilon,b.ZMin-epsilon]:
                yield refine_line([(x,y,z) for x,y in path],creases)

def posed_slots(seq):
    if not any(H.settings(o)[0]!='Off' for o in seq):return []
    stock,mid,creases=setup(seq)
    lines=list(paths(seq,stock,creases))
    motion=Motion([p for line in lines for p in line],creases,mid)
    xyz=motion.pose([0 if o.Flat else 1 for o in seq])
    f=B.frame(seq[-1].Source)
    world=[tuple(f.multVec(B.V(*pt))) for pt in xyz]
    start=0
    output=[]
    for line in lines:
        output.append(world[start:start+len(line)])
        start+=len(line)
    return output

class Rig:
    def __init__(self,seq):
        self.seq=seq
        self.board=wood.base(seq[-1].Source)
        stock,mid,self.creases=setup(seq)
        vertices,tri=stock.tessellate(.06)
        coords,self.faces=refine_mesh([tuple(v) for v in vertices],tri,self.creases)
        self.count=len(coords)
        self.groups=[]
        for lines in ([refine_line([tuple(v) for v in e.discretize(Deflection=.06)],self.creases)
                       for e in stock.Edges],paths(seq,stock,self.creases)):
            start=len(coords)
            cells=[]
            for line in lines:
                n=len(coords)-start
                cells.append(range(n,n+len(line)))
                coords.extend(line)
            self.groups.append((slice(start,len(coords)),cells))
        self.motion=Motion(coords,self.creases,mid)
        self.flat=self.motion.points
        self.initial=[0 if o.Flat else 1 for o in seq]

    def bounds(self):
        samples=[self.motion.pose([u]*len(self.seq))[:self.count] for u in (0,.33,.67,1)]
        samples.extend(self.motion.pose([int(j<i) for j in range(len(self.seq))])[:self.count]
                       for i in range(1,len(self.seq)))
        lo=np.min([p.min(0) for p in samples],0)
        hi=np.max([p.max(0) for p in samples],0)
        return tuple(v for pair in zip(lo,hi) for v in pair)
