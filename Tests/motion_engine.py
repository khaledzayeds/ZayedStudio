"""Rigid moves, grounded components, score attachment, assembly and flat job."""
import FreeCAD as A,Part
import component_motion as C,vector_panels as P,face_mate as F,flat_parts,part_refs,body_ops
from pathlib import Path
V=A.Vector
d=A.newDocument()
d.UndoMode=1
plate=d.addObject('Part::Feature','Plate')
plate.Shape=Part.makeBox(100,80,3)
data=dict(filename='panel.svg',width=30,height=20,x=0,y=0,angle=0,selected=[0],
          paths=[dict(op='Cut',points=[(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5),(-.5,-.5)])],
          scores=[dict(op='Engrave',points=[(-.4,0),(.3,.2)])])
panel=P.make(d,[(data,'Rib','XY',(140,0,0),0)],3,False)[0]
job=flat_parts.extract([panel],3)
def unchanged(obj):
    p=flat_parts.extract([obj],3)
    assert p==job and p[0][1].marks==job[0][1].marks
    f,marks=part_refs.scores(obj)
    point=f.multVec(V(*marks[0][0],0))
    assert Part.Vertex(point).distToShape(obj.Shape)[0]<1e-6
C.pin(plate,True)
try:C.apply(plate,[1]*6)
except ValueError:pass
else:raise AssertionError('Grounded move')
params=[10,20,7,90,0,35]
move=C.apply(panel,params)
assert (move.Shape.BoundBox.Center-V(150,20,8.5)).Length<1e-5
assert panel.Name in body_ops.operands(d)
unchanged(move)
C.apply(move,[0]*6)
assert (move.Shape.BoundBox.Center-panel.Shape.BoundBox.Center).Length<1e-5
d.undo()
d.recompute()
assert C.values(move)==params
d.redo()
d.recompute()
def face(o,n):
    return o,next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if (f.normalAt(0,0)-n).Length<1e-6)
base,part=face(plate,V(0,0,1)),face(move,V(0,0,-1))
C.pin(move,True)
try:F.apply(base,part,[0]*4)
except ValueError:pass
else:raise AssertionError('Grounded mate')
C.pin(move,False)
mate=F.apply(base,part,[0,0,0,30])
unchanged(mate)
assert (mate.Shape.BoundBox.Center-V(50,40,4.5)).Length<1e-5
file=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(file)
A.closeDocument(d.Name)
d=A.openDocument(file)
assert C.fixed(d.Plate)
unchanged(d.FaceMate)
F.apply(*F.links(d.FaceMate),[3,4,2,55],d.FaceMate)
unchanged(d.FaceMate)
print('PASS END')
