"""Live planes, external projections, undo and file persistence."""
import FreeCAD as A,Part
from pathlib import Path
import model as M,reference_planes as R,foundation
V=A.Vector
d=A.newDocument()
d.UndoMode=1
base=M.sketch(d)
M.profile(base,'box',(80,50))
pad=M.solid(base,False,4)
top=M.topface(pad)
bottom=next((pad,'Face%d'%i) for i,f in enumerate(pad.Shape.Faces,1) if f.normalAt(0,0).z<-.99)
face=pad.Shape.getElement(top[1])
def key(shape,kind):
    return (pad,kind+str(next(i for i,e in enumerate(getattr(pad.Shape,kind+'s' if kind=='Edge' else 'Vertexes'),1) if e.isSame(shape))))
edge=key(face.Edges[0],'Edge')
vertices=[key(v,'Vertex') for v in face.Vertexes[:3]]
mid=R.change(d,'Midplane',[top,bottom])
pts=R.change(d,'Three points',vertices)
assert abs(mid.Placement.Base.z-2)<1e-6 and abs(pts.Placement.Base.z-4)<1e-6
for mode,refs in [('Midplane',[top,top]),('Three points',vertices[:2]+vertices[:1])]:
    try:R.change(d,mode,refs)
    except ValueError:pass
    else:raise AssertionError(mode)
wing=R.change(d,'Angle',[top,edge],45,start=True)
M.profile(wing,'box',(25,12))
rib=M.solid(wing,False,3)
pl=next(o for o in d.Objects if R.ours(o) and o.PlaneMode=='Angle')
def normal():return wing.Placement.Rotation.multVec(V(0,0,1)).z
assert abs(normal()-2**-.5)<1e-6
R.change(d,'Angle',[top,edge],60,pl)
assert abs(normal()-.5)<1e-6
d.undo()
d.recompute()
assert abs(normal()-2**-.5)<1e-6
d.redo()
d.recompute()
print('PASS angle, undo and redo')
lidSketch=R.change(d,'Offset',[top],10,start=True)
R.project(lidSketch,[top])
lid=M.solid(lidSketch,False,3)
def check(width,z):
    assert abs(lid.Shape.Volume-width*50*3)<1e-5 and abs(lid.Shape.BoundBox.ZMin-z-10)<1e-6
    assert abs(mid.Placement.Base.z-z/2)<1e-6 and abs(pts.Placement.Base.z-z)<1e-6
    assert abs(rib.Shape.Volume-900)<1e-5
check(80,4)
M.resize(base,9,110)
M.resize(pad,-1,6)
check(110,6)
edges=R.new_sketch(mid)
R.project(edges,[edge])
assert len(edges.Shape.Edges)==1
assert lid in foundation.dependents(pad)
names=[o.Name for o in [base,pad,mid,pts,rib,lid,edges]]
path=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(path)
A.closeDocument(d.Name)
d=A.openDocument(path)
base,pad,mid,pts,rib,lid,edges=map(d.getObject,names)
M.resize(base,9,125)
M.resize(pad,-1,8)
check(125,8)
assert len(edges.Shape.Edges)==1
print('PASS END')
