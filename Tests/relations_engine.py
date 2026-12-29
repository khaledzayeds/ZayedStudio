import FreeCAD as A, Part, model as M, sketch_ops as X, foundation as F
V=A.Vector
def test():
    d=A.newDocument()
    d.UndoMode=1
    for plane,normal in [('XZ',(0,-1,0)),('YZ',(1,0,0))]:
        s=M.sketch(d,plane)
        assert (s.Placement.Rotation.multVec(V(0,0,1))-V(*normal)).Length<1e-6
    s=M.sketch(d)
    s.addGeometry(Part.LineSegment(V(0,0,0),V(40,2,0)))
    s.addGeometry(Part.LineSegment(V(45,5,0),V(44,50,0)))
    s.addGeometry(Part.Circle(V(20,20,0),V(0,0,1),3))
    s.addGeometry(Part.Circle(V(21,21,0),V(0,0,1),6))
    s.addGeometry(Part.Arc(V(10,80,0),V(20,90,0),V(30,80,0)))
    d.recompute()
    X.relation(s,0,None,'Horizontal')
    X.relation(s,1,None,'Vertical')
    X.relation(s,0,1,'Coincident',(2,1))
    X.relation(s,0,1,'Equal')
    X.relation(s,2,3,'Concentric')
    assert (s.getPoint(2,3)-s.getPoint(3,3)).Length<1e-6
    assert abs(s.Geometry[0].length()-s.Geometry[1].length())<1e-6
    X.modify(s,'Constraint',4)
    assert len(s.Constraints)==4
    X.modify(s,'Construction',4)
    assert s.getConstruction(4)
    for i in (4,2,0):
        before=len(s.Constraints)
        X.modify(s,'Geometry',i)
        assert s.GeometryCount==4
        d.undo();d.recompute()
        assert s.GeometryCount==5 and len(s.Constraints)==before
    assert len(F.problems(s))>=2
    q=M.sketch(d)
    F.append(q,'Circle',(0,0),(5,0))
    F.append(q,'Circle',(7,0),(12,0))
    X.check(q)
    assert len(F.problems(q))==2
    print('PASS planes, constraints, delete, undo, construction, open and intersecting profiles')
test()
