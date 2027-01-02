"""Exercise the paired seat on the seven-panel sample produced by house59_test."""
import FreeCAD as A,Part,Sketcher,component_motion as CM,model as M,smart_joint,flat_parts
from pathlib import Path
from Core import flat_layout as L
import sys,math
root=Path(sys.argv[2]).resolve()
root.mkdir(exist_ok=True)
d=A.openDocument(str(Path(sys.argv[1]).resolve()))
d.UndoMode=1
p=[o for o in d.Objects if CM.ours(o)]
assert len(p)==7
for sk in (d.Sketch,d.Sketch001):
    idx=sk.addConstraint(Sketcher.Constraint('DistanceY',2,2,80.))
    sk.renameConstraint(idx,'PeakHeight')
    if sk==d.Sketch:peak=idx
    else:sk.setExpression('Constraints.PeakHeight','Sketch.Constraints.PeakHeight')
d.recompute()
for obj,sign in zip(p[5:],(-1,1)):
    refs=[(b,next('Face%d'%i for i,f in enumerate(b.Shape.Faces,1) if f.normalAt(0,0).z>.8 and f.normalAt(0,0).x*sign>.5)) for b in p[:2]]
    CM.attach(obj,refs)
print('linked')
def verify(d,h):
    assert not any('Invalid' in o.State for o in d.Objects)
    p=[o for o in d.Objects if CM.ours(o)]
    for o in p[:2]:
        assert abs(o.Shape.BoundBox.ZMin-3)<1e-5 and abs(o.Shape.BoundBox.ZMax-3-h)<1e-5
    for o in p[5:]:
        assert abs(abs(CM.values(o)[4])-math.degrees(math.atan((h-50)/50)))<1e-5
        for b,k in CM.seat_refs(o):
            face=b.Shape.getElement(k)
            assert abs(o.Shape.common(face).Area-face.Area)<1e-5
    out=[o for o in d.Objects if hasattr(o,'JointSource') and o.Visibility and not any(hasattr(c,'TabEdge') for c in o.InList)]
    assert len(out)==7
    for i,o in enumerate(out):
        for b in out[:i]:assert o.Shape.common(b.Shape).Volume<1e-5
    parts=flat_parts.extract(out,3)
    assert len(parts)==7 and sum(len(r[1]) for r in parts)==27
    L.write(root/('Height%d.dxf'%h),L.pack(parts,600,400,3),600,400)
    print('PASS height',h)
verify(d,80)
path=root/'House60.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
d.UndoMode=1
M.resize(d.Sketch,peak,85)
verify(d,85)
d.undo()
d.recompute()
verify(d,80)
d.redo()
d.recompute()
try:M.resize(d.Sketch,peak,100)
except ValueError:print('PASS short blank rejected')
else:raise AssertionError('accepted a short panel')
verify(d,85)
d.save()
A.closeDocument(d.Name)
print('PASS END')
