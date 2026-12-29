import FreeCAD as A, Part
from pathlib import Path
import math,time
import numpy as np
from Core.flex import Motion,Crease,timeline
import wood_bend as B,flex_rig as R
root=Path(__file__).parent
d=A.openDocument(str(root/'Living-Hinges.FCStd'))
seq=B.features(d)
rig=R.Rig(seq)
m=rig.motion
flat=m.pose([0,0,0])
assert np.array_equal(flat,rig.flat)
print('points',rig.count,'faces',len(rig.faces),'total',len(flat))
assert len(rig.groups[-1][1])==166
def compare(factors):
    for o,t in zip(seq,factors):o.Flat=not t
    d.recompute()
    B.validate(seq[-1])
    shape=B.local(seq[-1],B.frame(seq[-1].Source))
    points=m.pose(factors)[:rig.count]
    b=shape.optimalBoundingBox()
    for axis,(lo,hi) in enumerate([(b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax)]):
        assert abs(points[:,axis].min()-lo)<.04 and abs(points[:,axis].max()-hi)<.04,(axis,lo,hi,points[:,axis].min(),points[:,axis].max())
    faces=Part.makeCompound(shape.Faces)
    sampled=points[::max(1,len(points)//48)]
    err=max(faces.distToShape(Part.Vertex(A.Vector(*p)))[0] for p in sampled)
    print('pose',factors,'sampled surface deviation',err)
    assert err<.01
compare([1,1,1])
compare([1,0,1])
compare([0,1,0])
assert timeline(.5,3,True)==[1,.5,0] and timeline(.5,3,False)==[.5,.5,.5]
start=time.perf_counter()
for i in range(101):assert np.isfinite(m.pose(timeline(i/100,3,True))).all()
print('101 transforms in seconds',time.perf_counter()-start)
# A single bend preserves sampled neutral length and keeps the board thickness constant.
x=np.linspace(-20,20,501)
grid=[[u,0,z] for z in (-2,0,2) for u in x]
for angle in (-90,120):
    single=Motion(grid,[Crease(1,0,0,angle,32,(0,0))],0)
    for f in [0,.1,.5,.75,1]:
        bot,mid,top=single.pose([f]).reshape(3,len(x),3)
        assert np.allclose(np.linalg.norm(top-bot,axis=1),4)
        assert abs(np.linalg.norm(np.diff(mid,axis=0),axis=1).sum()-40)<.0001
print('PASS END')
