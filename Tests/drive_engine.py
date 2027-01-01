import FreeCAD as A
from pathlib import Path
import axis_engine as X
import joint_drive as D
import face_mate as F
import model as M
import body_ops as B
import Part

d = A.newDocument()
d.UndoMode = 1
hub, shaft, hole = X.fixture(d)
m = F.apply(X.cyl(hub,7), X.cyl(shaft,6), [0,0,0,0], concentric=True)
s = M.sketch(d, body=B.new(d))
M.profile(s, 'box', (16,12))
cap = M.solid(s, False, 4)


def face(obj, z):
    return obj, next('Face%d'%i for i,f in enumerate(obj.Shape.Faces,1)
                     if f.normalAt(0,0).z*z > .999)


top = F.apply(face(m,1), face(cap,-1), [0]*4)
stop = d.addObject('Part::Feature','Stop')
stop.Shape = Part.makeBox(60,60,5,A.Vector(20,20,46))
d.recompute()


def move(obj, kind, angle, distance):
    limits = [-60,60,0,15]
    with D.session(obj,kind) as doc:
        result = D.preview(doc,obj,kind,limits,angle,distance)
        poses = [(o,shape.Placement) for o,shape in result]
    D.commit(obj,kind,limits,angle,distance,poses,[d.Pocket,d.Stop])


args = (m,'Cylindrical',[-60,60,0,20],30,5)
extra = (top,0,2)
with D.session(m,args[1]) as session:
    assert len(session[1]) == 2
    shapes = D.preview(session,*args,extra)
    assert abs(shapes[1][1].BoundBox.ZMax-45)<1e-5
    D.check_path(session,args,[hub,stop],extra)
    poses = [(obj,shape.Placement) for obj,shape in shapes]
D.commit(*args,poses,[hub,stop],extra)
assert top.Gap==2 and abs(top.Shape.BoundBox.ZMax-45)<1e-5
d.undo()
assert top.Gap==0 and m.Gap==0
ring = d.addObject('Part::Feature','Ring')
origin = A.Vector(50,50,46)
ring.Shape = Part.makeCylinder(14,1,origin).cut(Part.makeCylinder(7,1,origin))
d.recompute()
args = (m,'Cylindrical',[-60,60,0,20],0,16)
with D.session(m,args[1]) as session:
    D.check(D.preview(session,*args),[ring])
    try:
        D.check_path(session,args,[ring])
    except ValueError as exc:
        assert 'Overlap' in str(exc), exc
    else:
        raise AssertionError('Intermediate stop missed')
assert top.Gap==0 and m.Gap==0
move(m,'Cylindrical',30,5)
assert abs(top.Shape.BoundBox.ZMax-43)<1e-5
d.undo()
assert abs(top.Shape.BoundBox.ZMax-38)<1e-5
d.redo()
assert D.settings(m)==('Cylindrical',[-60,60,0,15])
for angle, distance, error in [(70,5,'Outside'),(30,10,'Overlap')]:
    try:
        move(m,'Cylindrical',angle,distance)
    except ValueError as exc:
        assert error in str(exc),exc
    else:
        raise AssertionError(error)
    assert abs(top.Shape.BoundBox.ZMax-43)<1e-5
path = str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(path)
A.closeDocument(d.Name)
d = A.openDocument(path)
m = d.AxisMate
assert D.settings(m)==('Cylindrical',[-60,60,0,15])
move(m,'Revolute',-15,5)
move(m,'Slider',-15,2)
assert abs(d.FaceMate.Shape.BoundBox.ZMax-40)<1e-5
try:
    F.apply(*F.links(m),[0,0,2,0],m,True)
except ValueError as exc:
    assert 'Locked' in str(exc)
else:
    raise AssertionError('Lock bypass')
move(d.FaceMate,'Slider',0,1)
assert abs(d.FaceMate.Shape.BoundBox.ZMax-41)<1e-5
# A rigid descendant must participate in the preview and committed motion.
import component_motion as CM
pin=d.addObject('Part::Feature','Pin')
pin.Shape=Part.makeBox(1,1,1,A.Vector(50,50,41))
child=CM.link(d.FaceMate,pin)
move(d.FaceMate,'Slider',0,2)
assert abs(child.Shape.BoundBox.ZMax-43)<1e-5
print('PASS END')
