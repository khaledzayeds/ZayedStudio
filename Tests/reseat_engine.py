import FreeCAD as A,Part
import math
from pathlib import Path
import smart_joint as J,model as M,flat_parts,part_refs
from Core import flat_layout,vector_art
import ezdxf
V=A.Vector
d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
M.profile(s,'box',(100,60))
b=M.solid(s,False,3)
a=d.addObject('Part::Feature','Rib')
a.Shape=Part.makeBox(80,3,35,V(10,20,3))
face=next('Face%d'%i for i,f in enumerate(b.Shape.Faces,1) if f.normalAt(0,0).z>.999)
def low(a):
    return min((e.CenterOfMass.z,'Edge%d'%i) for i,e in enumerate(a.Shape.Edges,1) if e.Length>70)[1]
o=J.apply((a,low(a)),(b,face),J.DEFAULTS)
def check(h):
    t,r=d.TabResult,d.SlotResult
    assert abs(t.Shape.Volume-8400-90*h)<1e-5 and abs(r.Shape.Volume-5910*h)<1e-5
    assert abs(t.Shape.BoundBox.ZMax-35-h)<1e-6
    assert abs(part_refs.trace(t)[1].Base.z-h+3)<1e-6
    assert abs(d.Rib.Shape.BoundBox.ZMin-3)<1e-6
check(3)
M.resize(b,-1,4)
check(4)
d.undo()
check(3)
d.redo()
check(4)
path=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(path)
A.closeDocument(d.Name)
d=A.openDocument(path)
check(4)
o=d.SmartJoint
a,b=d.Rib,d.Pad
try:J.build(*J.refs(o),dict(J.DEFAULTS,FollowFace=False))
except ValueError:pass
else:raise AssertionError('strict seat')
a.addProperty('App::PropertyBool','AssemblyFixed')
a.AssemblyFixed=True
try:J.build(*J.refs(o),J.DEFAULTS)
except ValueError as exc:assert 'fixed panel' in str(exc)
else:raise AssertionError('Fixed rib moved')
a.AssemblyFixed=False
print('PASS floor 3/4 undo redo reopen')
M.resize(b,-1,3)
for angle in (30,-30):
    shape=Part.makeBox(80,3,35,V(10,20,3))
    shape.rotate(V(10,20,3),V(1,0,0),angle)
    shape.rotate(V(50,20,3),V(0,0,1),12)
    a.Shape=shape
    tab,slot=J.build((a,low(a)),(b,face),J.DEFAULTS)
    assert abs(slot.Volume-(18000-90*math.sqrt(27)))<1e-5,slot.Volume
    assert abs(tab.Volume-(8400+90*math.sqrt(27)))<1e-5
    assert tab.common(slot).Volume<1e-6
    for shape in (tab,slot):
        obj=d.addObject('Part::Feature','Panel')
        obj.Shape=shape
        assert flat_parts.extract([obj],3,0)
    parts=flat_parts.extract([obj],3,0)
    path=Path(__file__).with_suffix('.dxf')
    flat_layout.write(path,flat_layout.pack(parts,150,100,2,False),150,100)
    slots=[]
    for row in ezdxf.readfile(path).modelspace():
        if row.dxf.layer!='CUT':continue
        points=list(row.get_points('xy'))
        if len(points)==4:
            lengths=sorted(math.dist(p,q) for p,q in zip(points,points[1:]+points[:1]))
            if lengths[-1]<20:slots.append(lengths)
    assert len(slots)==3,slots
    for lengths in slots:
        assert max(abs(x-y) for x,y in zip(lengths,[math.sqrt(27)]*2+[10]*2))<.001,lengths
print('PASS tilted +/-30 with 12 degree yaw, flat profiles')
print('PASS END')
