def verify():
    import FreeCAD as A, zayed_forms as F, model as M, pathlib
    for name in ('Loft','Sweep','Revolve','Surface'):
        d=A.openDocument(str(pathlib.Path.cwd()/(name+'.FCStd')))
        objs=[s for s in d.Objects if F.ours(s)]
        assert objs
        for o in objs:o.touch()
        d.recompute()
        F.check(d)
        out=objs[-1]
        original=out.Shape.Area
        if name=='Surface':
            s=out.Sources[0]
            pts=list(s.Points)
            pts[1]=pts[1]+A.Vector(9,0,3)
            F.change(d,s.Operation,points=pts,obj=s)
        elif name=='Revolve':
            F.change(d,'Revolve',out.Sources,axis='Y',angle=360,obj=out)
        elif name=='Sweep':
            M.resize(d.Sketch,2,16)
        else:
            M.resize(d.Sketch001,2,126)
        d.recompute()
        F.check(d)
        assert abs(original-out.Shape.Area)>.01
        print('PASS',name,round(original,3),round(out.Shape.Area,3),flush=True)
        A.closeDocument(d.Name)
verify()
