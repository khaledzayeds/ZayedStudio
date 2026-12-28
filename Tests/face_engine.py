def run():
    import FreeCAD as A,Part,model as M,face_ops as O
    import zayed_forms,math
    from pathlib import Path
    d=A.openDocument(str(Path('Loft.FCStd').resolve()))
    o=d.ZLoft
    print([type(f.Surface).__name__ for f in o.Shape.Faces])
    sub=O.nearest(o,(52,55,174))
    face=o.Shape.getElement(sub)
    print(sub,O.frame(face))
    s=d.addObject(M.SK,'Sketch')
    s.AttachmentSupport=[(o,[sub])]
    s.MapMode='FlatFace';d.recompute()
    print(s.Placement,s.AttachmentSupport)
    v=s.Placement.inverse().multVec(face.CenterOfMass)
    M.profile(s,'circle',(v.x,v.y,12))
    f=O.apply(s,True,6)
    assert abs(o.Shape.Volume-f.Shape.Volume-216*math.pi)<.05
    fn=str(Path('Tests/Cap.FCStd').resolve())
    d.saveAs(fn);A.closeDocument(d.Name)
    d=A.openDocument(fn);d.FaceCut.touch();d.recompute()
    O.validate(d)
    print('PASS cap and reopen',d.FaceCut.Shape.Volume)
run()
