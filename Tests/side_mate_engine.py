import FreeCAD as A
from pathlib import Path
import face_mate as F,model as M,body_ops as B
V=A.Vector
d=A.newDocument()
d.UndoMode=1
def plate(w,h,t):
    s=M.sketch(d,body=B.new(d))
    M.profile(s,'box',(w,h))
    return M.solid(s,False,t)
def key(o,n):
    return next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if (f.normalAt(0,0)-n).Length<1e-6)
a,b=plate(100,60,3),plate(20,10,3)
base=(a,key(a,V(0,0,1)))
part=(b,key(b,V(0,0,-1)))
pairs=[(key(a,n),key(b,n)) for n in (V(1,0,0),V(0,1,0))]
def check(width):
    box=d.FaceMate.Shape.BoundBox
    assert abs(box.XMax-width+5)<1e-6 and abs(box.YMax-58)<1e-6 and abs(box.ZMin-3)<1e-6,box
m=F.apply(base,part,[-5,-2,0,0],pairs=pairs)
check(100)
try:F.apply(base,part,[0]*4,m,pairs=pairs[::-1])
except ValueError:pass
else:raise AssertionError('Conflicting guides')
check(100)
s=a.Profile[0]
i=next(i for i,name,_,_ in M.dimensions(s) if name=='Width')
M.resize(s,i,140)
check(140)
d.undo()
check(100)
d.redo()
check(140)
p=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(p)
A.closeDocument(d.Name)
d=A.openDocument(p)
assert F.guides(d.FaceMate)==pairs
M.resize(d.Pad.Profile[0],i,125)
check(125)
F.apply(*F.links(d.FaceMate),[0]*4,d.FaceMate,pairs=[pairs[0],('','')])
assert abs(d.FaceMate.Shape.BoundBox.Center.y-30)<1e-6
print('PASS END')
