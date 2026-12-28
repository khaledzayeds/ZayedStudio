def run():
    import FreeCAD as A, Part, model as M, direct_edit as E, sketch_chain as K
    import math
    d=A.newDocument('Edit');d.UndoMode=1
    s=K.build(d,None,None,[((0,0),(80,0),None)])
    print(s.DoF,s.FullyConstrained,s.ConflictingConstraints,s.RedundantConstraints,s.MalformedConstraints)
    assert E.state(s)=='free' and s.DoF==1
    q=E.Drag(s,0,2)
    p=q.move(115,8)
    assert abs(p.x-115)<.01 and abs(p.y)<.01
    q.cancel()
    assert abs(s.getPoint(0,2).x-80)<.001
    q=E.Drag(s,0,2);q.move(100,5);assert q.finish()
    d.undo();d.recompute();assert abs(s.getPoint(0,2).x-80)<.001
    d.redo();d.recompute();assert abs(s.getPoint(0,2).x-100)<.001
    print('PASS drag + H + undo/redo')
    E.dimension(s,0,108)
    assert E.state(s)=='fixed' and s.DoF==0
    E.dimension(s,0,130)
    assert abs(s.getPoint(0,2).x-130)<.001
    E.place(s,{'0':(40,55)})
    assert E.slots(s)['0']==(40,55)
    print('PASS fixed and label')
    t=M.sketch(d);M.profile(t,'box',(100,50));print('rectangle',E.state(t))
    assert E.state(t)=='fixed'
    t.addConstraint(K.C('Horizontal',0));d.recompute()
    assert E.state(t)=='error'
    print('PASS redundant detected')
run()
