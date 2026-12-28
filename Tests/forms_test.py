def run():
    import FreeCAD as A, model as M, zayed_forms as F, math, pathlib, sys
    V=A.Vector
    root=pathlib.Path.cwd()
    d=A.newDocument('Linked')
    d.UndoMode=1
    def circle(x,y,dia,z):
        s=M.sketch(d)
        M.profile(s,'circle',(x,y,dia))
        F.move(s,V(0,0,z))
        return s
    a=circle(20,20,20,0)
    b=circle(20,20,40,60)
    o=F.change(d,'Loft',[a,b])
    print('Loft',o.Shape.Volume,flush=True)
    assert abs(o.Shape.Volume-math.pi*14000)<.01
    F.move(b,V(0,0,90))
    assert abs(o.Shape.Volume-math.pi*21000)<.01
    f=F.change(d,'Surface loft',[a,b])
    assert not f.Shape.Solids
    face=F.change(d,'Planar face',[a])
    assert abs(face.Shape.Area-math.pi*100)<.01
    r=F.change(d,'Revolve',[a],axis='Y',angle=180)
    assert abs(r.Shape.Volume-2000*math.pi**2)<.01
    print('PASS revolve, face, loft, edit')
    path=F.change(d,'Polyline 3D',points=[V(20,20,0),V(20,20,80)])
    pipe=F.change(d,'Sweep',[a,path])
    assert abs(pipe.Shape.Volume-math.pi*8000)<.01
    skin=F.change(d,'Surface sweep',[a,path])
    assert not skin.Shape.Solids
    print('PASS sweep solid and surface')
    pts=[V(20,20,0),V(20,20,35),V(30,20,70),V(55,30,110)]
    sp=F.change(d,'Spline 3D',points=pts)
    bz=F.change(d,'Bezier',points=[p+V(70,0,0) for p in pts])
    surf=F.change(d,'Ruled surface',[sp,bz])
    bent=F.change(d,'Sweep',[a,sp])
    print('PASS curves and ruled, curved sweep',bent.Shape.Volume)
    fn=str(root/'Tests'/'Linked.FCStd')
    d.saveAs(fn)
    A.closeDocument(d.Name)
    d=A.openDocument(fn)
    before=d.ZLoft.Shape.Volume
    M.resize(d.Sketch,2,24)
    d.recompute()
    F.check(d)
    assert d.ZLoft.Shape.Volume>before and abs(d.ZSweep.Shape.Volume-math.pi*144*80)<.01
    print('PASS reopen + linked changes')
    A.closeDocument(d.Name)
run()
