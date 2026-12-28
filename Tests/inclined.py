def run():
    import FreeCAD as A,Part,face_ops as O, model as M,math
    V=A.Vector
    d=A.newDocument('Slope')
    b=d.addObject('Part::Feature','Block')
    shape=Part.makeBox(100,70,20)
    shape.rotate(V(),V(1,0,0),35)
    b.Shape=shape;d.recompute()
    f=max(shape.Faces,key=lambda f:f.CenterOfMass.z)
    p=A.Rotation(V(1,0,0),35).multVec(V(50,35,20))
    sub=O.nearest(b,tuple(p));face=b.Shape.getElement(sub)
    frame=O.frame(face)
    s=d.addObject(M.SK,'Sketch')
    s.AttachmentSupport=[(b,[sub])];s.MapMode='FlatFace';d.recompute()
    s.AttachmentOffset=A.Placement(V(),s.Placement.Rotation.inverted().multiply(frame.Rotation));d.recompute()
    q=s.Placement.inverse().multVec(p)
    M.profile(s,'circle',(q.x,q.y,10))
    cut=O.apply(s,True,4)
    assert abs(cut.Shape.Volume-(140000-100*math.pi))<.001
    M.resize(s,2,12)
    O.validate(d)
    assert abs(cut.Shape.Volume-(140000-144*math.pi))<.001
    print('PASS inclined face 35deg, changed diameter',cut.Shape.Volume)
run()
