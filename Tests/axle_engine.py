import FreeCAD as A, Part
from pathlib import Path
import model as M, body_ops as B, foundation as FD, sketch_ops as X, axle_mate as F
V=A.Vector

def plate(d,w,h,holes,t=3):
    b=B.new(d);s=M.sketch(d,body=b)
    FD.append(s,'Rectangle',(0.,0.),(w,h))
    for x,y,r in holes:FD.append(s,'Circle',(x,y),(x+r,y))
    X.check(s);return M.solid(s,False,t),s

def hole(o,x,y,z):
    return next(n for n,r,c in F.circles(o) if (c-V(x,y,z)).Length<1e-6)

def centre(view,x,y,z):
    return view.Component.Placement.multVec(V(x,y,z))

def refused(fn):
    try:fn()
    except ValueError as e:print('refused:',e);return
    raise AssertionError('accepted')

d=A.newDocument();d.UndoMode=1
base,bs=plate(d,150.,55.,[(27.,8.,2.5),(123.,8.,2.5)])
bar,brs=plate(d,116.,20.,[(10.,10.,2.5),(106.,10.,2.5)])
# gap, and both sides of the fixed face
view=F.apply(base,hole(base,27,8,3),bar,hole(bar,10,10,0),gap=1.)
assert (centre(view,10,10,0)-V(27,8,4)).Length<1e-4 and abs(view.Shape.BoundBox.ZMin-4)<1e-4,view.Shape.BoundBox
joint=F.mates_of(view)[0]
# a second pin with matching spacing holds; the solver must keep both
F.apply(base,hole(base,123,8,3),view,hole(bar,106,10,0),gap=1.)
assert (centre(view,10,10,0)-V(27,8,4)).Length<1e-4 and (centre(view,106,10,0)-V(123,8,4)).Length<1e-4
print('PASS two pins')
# a change that breaks the two-pin spacing is rolled back
dim=next(i for i,c in enumerate(bs.Constraints) if c.Name=='CenterX')
def move(value):
    with M.transaction(d,'move hole'):
        bs.setDatum(dim,value)
refused(lambda:move(40.))
assert abs(bs.Constraints[dim].Value-27)<1e-9 and (centre(view,10,10,0)-V(27,8,4)).Length<1e-4
print('PASS conflict rolled back')
d.undo();d.recompute()
assert len(F.joints(d))==1
move(40.)
assert (centre(view,10,10,0)-V(40,8,4)).Length<1e-4,centre(view,10,10,0)
assert abs(view.Shape.BoundBox.XMin-30)<1e-4,view.Shape.BoundBox
d.undo();d.recompute()
assert (centre(view,10,10,0)-V(27,8,4)).Length<1e-4
print('PASS follows hole, undo')
F.apply(base,joint.Reference1[1][0],view,joint.Reference2[1][0],gap=2.,edit=joint)
assert abs(view.Shape.BoundBox.ZMin-5)<1e-4
refused(lambda:F.apply(base,hole(base,27,8,3),bar,hole(bar,10,10,0),flip=True,edit=joint))
refused(lambda:F.apply(view,hole(bar,10,10,0),base,hole(base,27,8,3)))
file=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(file);A.closeDocument(d.Name)
d=A.openDocument(file);d.UndoMode=1
view=F.views(d)[0]
s=d.getObject(bs.Name) if False else d.Sketch
with M.transaction(d,'move hole'):
    s.setDatum(dim,35.)
assert (centre(view,10,10,0)-V(35,8,5)).Length<1e-4,centre(view,10,10,0)
print('PASS edit gap, reopen')
F.remove(view)
assert not d.getObject(F.ASM) and not F.views(d) and not F.joints(d)
d.undo();d.recompute()
assert len(F.joints(d))==1 and F.views(d)
print('PASS remove and undo')
print('PASS END')
