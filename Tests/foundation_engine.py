import FreeCAD as A,model as M,foundation as B,face_ops as O,sketch_ops as X
def run():
    d=A.newDocument()
    d.UndoMode=1
    s=M.sketch(d)
    B.append(s,'Rectangle',(0.,0.),(200.,100.))
    for i in (20,180):
        for j in (20,80):B.append(s,'Circle',(i,j),(i+4,j))
    X.check(s)
    f=O.apply(s,False,10)
    print(f.Shape.Volume,flush=True)
    assert abs(f.Shape.Volume-197989.38)<.01
    with M.transaction(d,'del'):
        s.delGeometry(7)
        X.check(s)
    assert abs(f.Shape.Volume-198492.04)<.01
    M.resize(s,8,300)
    face=O.nearest(f,(150,0,5))
    h=M.sketch(d,face=(f,face))
    frame=O.frame(f.Shape.getElement(face))
    h.AttachmentOffset=h.Placement.inverse().multiply(frame)
    B.append(h,'Rectangle',(-50.,-4.),(50.,4.))
    X.check(h)
    shelf=O.apply(h,False,40)
    print(shelf.Shape.Volume,flush=True)
    assert abs(shelf.Shape.Volume-330492.04)<.01
    M.resize(s,8,250)
    assert abs(shelf.Shape.Volume-280492.04)<.01
    print([o.Name for o in B.dependents(f)])
    B.remove([shelf])
    assert d.Body.Tip==f
    d.undo();d.recompute()
    assert abs(d.Body.Shape.Volume-280492.04)<.01
    B.remove(B.dependents(f))
    assert not M.features(d.Body)
    d.undo();d.recompute()
    assert abs(d.Body.Shape.Volume-280492.04)<.01
    print('PASS END')
run()
