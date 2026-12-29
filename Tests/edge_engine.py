import FreeCAD as A,Part
from pathlib import Path
import math
import model as M,edge_finish as E,face_ops as O
root=Path(__file__).parent
d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
M.profile(s,'box',(120,75))
p=M.solid(s,False,24)
def edges(o,fn):
    return ['Edge%d'%i for i,e in enumerate(o.Shape.Edges,1) if fn(e.BoundBox)]
names=edges(p,lambda b:b.ZLength>23 and b.YMin>74)
assert len(names)==2
f=E.apply(p,'Fillet',names,9)
assert abs(p.Shape.Volume-f.Shape.Volume-2*24*81*(1-math.pi/4))<.001
print('PASS fillet',f.Base,flush=True)
front=edges(f,lambda b:b.XLength>119 and b.ZMin>23 and b.YMax<.01)
c=E.apply(f,'Chamfer',front,3)
assert abs(f.Shape.Volume-c.Shape.Volume-120*4.5)<.001
print('PASS chamfer',c.Base,flush=True)
face=M.topface(c)
h=M.sketch(d,face=face)
M.profile(h,'circle',(35,35,22))
hole=O.apply(h,True,10,False,True)
def check(d,w,r,b):
    f,c,h=d.Fillet,d.Chamfer,d.Pocket
    M.check(d.Body)
    assert len(f.Base[1])==2 and len(c.Base[1])==1
    assert all(f.Base[0].Shape.getElement(n).BoundBox.YMin>74 for n in f.Base[1])
    assert c.Base[0].Shape.getElement(c.Base[1][0]).BoundBox.YMax<.001
    expected=w*75*24-2*24*r*r*(1-math.pi/4)-w*b*b/2-24*121*math.pi
    assert abs(h.Shape.Volume-expected)<.001,(expected,h.Shape.Volume)
    assert d.Body.Tip==h and h.Visibility and not f.Visibility
check(d,120,9,3)
M.resize(s,next(i for i,cst in enumerate(s.Constraints) if cst.Name=='Width'),170)
E.apply(p,'Fillet',f.Base[1],12,f)
E.apply(f,'Chamfer',c.Base[1],5,c)
check(d,170,12,5)
try:E.apply(p,'Fillet',names,500,f)
except ValueError:pass
else:raise AssertionError('Invalid radius accepted')
check(d,170,12,5)
path=root/'Edge-Part.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
check(d,170,12,5)
E.apply(d.Pad,'Fillet',d.Fillet.Base[1],10,d.Fillet)
check(d,170,10,5)
print('PASS END')
