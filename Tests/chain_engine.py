def test():
    import FreeCAD as A,sketch_chain as S,model as M
    for sign in (1,-1):
        d=A.newDocument('SketchCheck');d.UndoMode=1
        a=(0,0);b=(100,0);c=(100,sign*60);m=(125,sign*30);e=(0,sign*60)
        s=S.build(d,None,None,[(a,b,None),(b,c,m),(c,e,None),(e,a,None)])
        print('relations',[q.Type for q in s.Constraints],s.Shape.Wires[0].isClosed())
        print('before',S.measure(s,0),S.measure(s,1))
        S.dimension(s,0,120);S.dimension(s,1,40)
        print('after',S.measure(s,0),S.measure(s,1))
        assert s.Shape.Wires[0].isClosed()
        pad=M.solid(s,False,12);assert pad.Shape.isValid()
        print('PASS',sign,pad.Shape.Volume)
        A.closeDocument(d.Name)
test()
