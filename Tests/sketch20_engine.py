import FreeCAD as A, Part, math
import model as M, sketch_ops as X, foundation as F, face_ops as O
from pathlib import Path
V=A.Vector

def run():
    import sketch_snap
    candidates=sketch_snap.candidates([Part.LineSegment(V(0,0,0),V(100,0,0)),
        Part.LineSegment(V(20,-10,0),V(20,20,0)),Part.Circle(V(60,20,0),V(0,0,1),10)],(30,10))
    for name in ['Midpoint','Intersection','Perpendicular','Center','Tangent']:
        assert any(label.startswith(name) for p,label in candidates),name
    print('PASS snap targets')
    def new():
        d=A.newDocument()
        d.UndoMode=1
        return M.sketch(d)
    def line(s,x,y,u,v):
        return s.addGeometry(Part.LineSegment(V(x,y,0),V(u,v,0)),False)
    for bevel in (False,True):
        s=new()
        F.append(s,'Rectangle',(0,0),(200,100))
        X.check(s)
        k=X.corner(s,0,2,5,bevel)
        assert s.DoF==0 and s.Shape.Wires[0].isClosed()
        M.resize(s,next(i for i,c in enumerate(s.Constraints) if c.Type=='Radius'),10)
        assert abs(F.region(s).Area-(20000-(50 if bevel else 100-math.pi*25)))<.001
        assert s.Shape.BoundBox.XLength==200
        print('PASS editable corner',bevel)
    s=new()
    line(s,0,0,20,0);line(s,0,15,20,15)
    line(s,-10,-10,-10,20)
    X.check(s)
    X.extend_to(s,0,1,2)
    assert abs(s.Geometry[0].StartPoint.x+10)<1e-6
    print('PASS extend')
    X.separation(s,(0,0),(1,0),30)
    assert abs((s.Geometry[0].EndPoint-s.Geometry[0].StartPoint).getAngle(s.Geometry[1].EndPoint-s.Geometry[1].StartPoint))<1e-5
    print('PASS parallel gap')
    s=new()
    line(s,0,0,20,0);line(s,0,15,20,15);line(s,0,-5,0,30)
    X.check(s)
    X.separation(s,(1,1),(0,0),6)
    X.relation(s,0,2,'Perpendicular')
    X.lock(s,1);X.lock(s,1)
    print('PASS normal gap, perpendicular, lock')
    s=new()
    line(s,-10,0,-5,2);line(s,11,3,6,6);line(s,0,-5,0,30)
    X.check(s)
    X.symmetry(s,(0,1),(1,1),2)
    print('PASS symmetry')
    s=new()
    F.append(s,'Rectangle',(0,0),(200,100))
    X.check(s)
    pad=M.solid(s,False,10)
    linked=X.convert(*M.topface(pad))
    second=O.apply(linked,False,10)
    assert abs(second.Shape.Volume-400000)<.001
    path=Path(__file__).parent/'Projected.FCStd'
    s.Document.saveAs(str(path))
    A.closeDocument(s.Document.Name)
    d=A.openDocument(str(path))
    M.resize(d.Sketch,8,250)
    assert abs(d.Body.Shape.Volume-500000)<.001
    print('PASS projection, save reopen and resize')
    print('PASS END')
run()
