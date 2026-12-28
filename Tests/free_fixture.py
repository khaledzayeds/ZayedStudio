def run():
    from pathlib import Path
    import FreeCAD as A, direct_edit as E, sketch_chain as K, model as M
    d=A.newDocument('FreeSketch')
    d.UndoMode=1
    p=[(0,0),(100,0),(100,55),(0,55),(0,0)]
    s=K.build(d,None,None,[(a,b,None) for a,b in zip(p,p[1:])])
    path=Path(__file__).resolve().with_name('Under-Defined.FCStd')
    d.saveAs(str(path))
    A.closeDocument(d.Name)
    d=A.openDocument(str(path));s=d.Sketch
    d.recompute()
    print('Reopened',s.DoF,E.state(s))
    assert s.DoF==2 and E.state(s)=='free'
    q=E.Drag(s,1,2);q.move(120,65);assert q.finish()
    assert abs(s.Shape.Length-370)<.01
    E.dimension(s,0,130);E.dimension(s,1,70)
    assert E.state(s)=='fixed'
    pad=M.solid(s,False,15)
    assert abs(pad.Shape.Volume-136500)<.001
    print('PASS free fixture, drag, dimensions, pad')
run()
