import FreeCAD as A, Part
from pathlib import Path
import model as M, body_ops as B, face_mate as F, foundation
V=A.Vector
d=A.newDocument()
d.UndoMode=1

def plate(w,h,t):
    b=B.new(d)
    s=M.sketch(d,body=b)
    M.profile(s,'box',(w,h))
    return M.solid(s,False,t)

def ref(o,n):
    return o,next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if (f.normalAt(0,0)-V(*n)).Length<1e-5)

a=plate(200,100,6)
b=plate(80,40,4)
c=plate(10,10,2)
up=(0,0,1);down=(0,0,-1)
x=F.apply(ref(a,up),ref(b,down),[10,0,0,90])
assert (x.Shape.BoundBox.Center-V(110,50,8)).Length<1e-6 and abs(x.Shape.BoundBox.XLength-40)<1e-6
y=F.apply(ref(x,up),ref(c,down),[5,0,1,0])
assert (y.Shape.BoundBox.Center-V(110,55,12)).Length<1e-6,y.Shape.BoundBox
profile=a.Profile[0]
width=next(i for i,name,_,_ in M.dimensions(profile) if name=='Width')
M.resize(profile,width,300)
assert (y.Shape.BoundBox.Center-V(160,55,12)).Length<1e-6
F.apply(*F.links(x),[0,0,2,0],x)
assert (y.Shape.BoundBox.Center-V(155,50,14)).Length<1e-6
d.undo()
assert (y.Shape.BoundBox.Center-V(160,55,12)).Length<1e-6
print('PASS chained resize, twist, edit, undo')
try:F.apply(ref(a,up),ref(c,down),[0]*4)
except ValueError:pass
else:raise AssertionError('duplicate')
file=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(file);A.closeDocument(d.Name)
d=A.openDocument(file)
assert F.ours(d.FaceMate) and F.ours(d.FaceMate001)
M.resize(d.Pad,-1,10)
assert (d.FaceMate001.Shape.BoundBox.Center-V(160,55,16)).Length<1e-6
foundation.remove(foundation.dependents(d.FaceMate))
assert d.getObject('FaceMate001') is None and d.Pad001.Visibility
x=F.apply(ref(d.Pad,(1,0,0)),ref(d.Pad001,down),[0,0,0,0])
assert abs(x.Shape.BoundBox.XMin-300)<1e-6
print('PASS reopen, dependency removal, side face')
print('PASS END')
