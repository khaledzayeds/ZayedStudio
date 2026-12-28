def run():
    import FreeCAD as A,Part,math,traceback
    import sketch_ops as X,sketch_chain as K,model as M
    v=A.Vector
    d=A.newDocument('Extra');d.UndoMode=1
    def lines(pairs):
        s=M.sketch(d)
        for a,b in pairs:s.addGeometry(Part.LineSegment(v(*a),v(*b)),False)
        d.recompute()
        return s
    failures=[]
    def test(name,fn):
        try:fn();print('PASS',name)
        except Exception:traceback.print_exc();failures.append(name)
    s=M.sketch(d)
    M.profile(s,'box',(100,60))
    def offset():
        o=X.duplicate(s,'Offset',5)
        print(o.Shape.BoundBox)
        assert abs(o.Shape.BoundBox.XLength-110)<.001
        assert o.Shape.Wires[0].isClosed()
    def mirror():
        m=X.duplicate(s,'Mirror','Y')
        assert abs(m.Shape.BoundBox.XMin+100)<.001 and m.Shape.Wires[0].isClosed()
    def trim():
        t=lines([((0,0),(100,0)),((20,-10),(20,10)),((70,-10),(70,10))])
        X.trim(t,0,(45,0))
        assert abs(t.Shape.Length-90)<.001
    def parallel():
        t=lines([((0,0),(70,0)),((0,20),(70,25))])
        X.relation(t,0,1,'Parallel')
        assert t.Constraints[-1].Type=='Parallel'
    def tangent():
        t=K.build(d,None,None,[((0,0),(60,0),None),((60,0),(60,40),(82,20))])
        X.relation(t,0,1,'Tangent')
        assert t.Constraints[-1].Type=='Tangent'
    def gap():
        t=lines([((0,0),(70,0)),((0,20),(70,25))])
        X.pair(t,'Gap',(0,1),(1,1),35)
        assert abs((t.getPoint(0,1)-t.getPoint(1,1)).Length-35)<.001
    def angle():
        t=lines([((0,0),(70,0)),((0,20),(70,45))])
        X.pair(t,'Angle',(0,0),(1,0),40)
        assert abs(math.degrees(t.Constraints[-1].Value)-40)<.01
    for fn in [offset,mirror,trim,parallel,tangent,gap,angle]:test(fn.__name__,fn)
    assert not failures,failures
run()
