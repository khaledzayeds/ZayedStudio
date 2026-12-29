import FreeCAD as A
import model as M,body_pattern as P,body_ops as B
from pathlib import Path
V=A.Vector
root=Path(__file__).parent
d=A.newDocument()
d.UndoMode=1
a=B.new(d)
s=M.sketch(d,body=a)
M.profile(s,'box',(30,16))
M.solid(s,False,8)
cfg=dict(Delta=V(55,5,0),Axis=2,Degrees=90.,Pivot=V(),UseCenter=True,Keep=False)
move=P.apply(a,'Move',cfg)
box=move.Shape.BoundBox
assert abs(box.XLength-16)<.001 and abs(box.Center.x-70)<.001 and abs(box.Center.y-13)<.001
mirror=P.apply(move,'Mirror',dict(Axis=0,Offset=0.,Keep=True))
assert sorted(round(q.CenterOfMass.x) for q in mirror.Shape.Solids)==[-70,70]
grid=dict(Delta=V(0,42,0),Count=3,Rows=2,RowStep=V(200,0,0))
line=P.apply(mirror,'Linear',grid)
assert len(line.Shape.Solids)==12 and B.available(d)==[line]
try:P.apply(mirror,'Linear',dict(grid,Delta=V(0,4,0)),line)
except ValueError:pass
else:raise AssertionError('Overlap accepted')
P.apply(a,'Move',dict(cfg,Delta=V(60,5,0)),move)
assert abs(line.Shape.BoundBox.XMin+83)<.001
print('PASS rotate translate mirror grid and upstream change',flush=True)
path=root/'Linked-Grid.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
assert len(d.LinearBody.Shape.Solids)==12
P.apply(d.MirrorBody,'Linear',dict(P.params(d.LinearBody),Count=4),d.LinearBody)
assert len(d.LinearBody.Shape.Solids)==16
A.closeDocument(d.Name)
d=A.newDocument()
d.UndoMode=1
def cylinder(x,y,dia,height):
    b=B.new(d)
    s=M.sketch(d,body=b)
    M.profile(s,'circle',(x,y,dia))
    M.solid(s,False,height)
    return b,s
base,_=cylinder(80,80,140,12)
tool,s=cylinder(132,80,10,20)
cfg=dict(Axis=2,Pivot=V(80,80,0),Degrees=360.,UseCenter=False,Count=8)
arc=P.build(tool,'Circular',dict(cfg,Degrees=-180.,Count=3))
assert sorted((round(q.CenterOfMass.x),round(q.CenterOfMass.y)) for q in arc.Solids)==[(28,80),(80,28),(132,80)]
ring=P.apply(tool,'Circular',cfg)
cut=B.combine('Subtract',base,ring)
def check(n,dia):
    import math
    expected=math.pi*(70**2-n*(dia/2)**2)*12
    print('holes',n,'diameter',dia,'volume',cut.Shape.Volume,flush=True)
    assert abs(cut.Shape.Volume-expected)<.001
    assert B.available(cut.Document)==[cut]
check(8,10)
P.apply(tool,'Circular',dict(cfg,Count=12),ring)
M.resize(s,next(i for i,c in enumerate(s.Constraints) if c.Name=='Diameter'),12)
check(12,12)
path=root/'Bolt-Circle.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
d.UndoMode=1
cut=d.Subtract
check(12,12)
P.apply(d.Body001,'Circular',dict(P.params(d.CircularBody),Count=6),d.CircularBody)
check(6,12)
print('PASS END')
