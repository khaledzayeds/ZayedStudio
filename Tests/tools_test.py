from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import FreeCAD as A, traceback, math
from pathlib import Path
from depth_dialog import Depth
import face_ops as O
T=QtTest.QTest;Q=C.Qt
root=Path(__file__).parent
def run(w):
    v=w.v
    def shot(n):
        W.QApplication.processEvents();v.draw();T.qWait(180)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/(n+'.png')))
    def drag(a,b):
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,b,15);T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
    def face(view):
        v.view(view)
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,v.rect().center())
        print('PICK',view,w.face,flush=True)
        assert w.face
    def drawCircle():
        w.buttons['Circle'].click()
        c=v.rect().center();drag(c,c+C.QPoint(16,0))
        s=w.item()
        assert s.TypeId=='Sketcher::SketchObject'
        return s
    def preview(cut,length,accept,through=False):
        errors=[];values=[]
        def enter():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                assert isinstance(dlg,Depth)
                dlg.length.setValue(length);dlg.all.setChecked(through)
                T.qWait(220)
                assert dlg.ok.isEnabled(),dlg.info.text()
                values.append(dlg.result.Volume)
                if accept:dlg.ok.click()
                else:dlg.reject()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(250,enter)
        w.solid(cut)
        assert not errors,errors
        return values[0]
    try:
        import sketch_chain as K
        w.new();T.qWait(100)
        def pos(p):
            v.r.SetWorldPoint(*p,1);v.r.WorldToDisplay()
            x,y,_=v.r.GetDisplayPoint()
            return C.QPoint(round(x),round(v.height()-1-y))
        def click(x,y):
            pt=pos((x,y,0))
            T.mouseMove(v,pt,20);T.mouseClick(v,Q.LeftButton,Q.NoModifier,pt)
        def dim(s,i,new):
            errors=[]
            def enter():
                dlg=W.QApplication.activeModalWidget()
                try:
                    assert isinstance(dlg,W.QInputDialog),str(dlg)
                    dlg.setDoubleValue(new);dlg.accept()
                except Exception:
                    errors.append(traceback.format_exc())
                    if dlg:dlg.reject()
            w.buttons['Smart Dimension'].click()
            g=s.Geometry[i];point=g.value((g.FirstParameter+g.LastParameter)/2)
            pt=pos(tuple(s.Placement.multVec(point)))
            T.mouseMove(v,pt,20)
            C.QTimer.singleShot(180,enter)
            T.mouseClick(v,Q.LeftButton,Q.NoModifier,pt)
            assert not errors,errors
            assert abs(K.measure(s,i)[1]-new)<.002,(K.measure(s,i),pt)
            print('PASS Smart Dimension',i,K.measure(s,i))
        import model as M,Part
        def tool(n):
            w.ribbon(1)
            w.buttons[n].click()
            assert w.pencil.active and w.pencil.tool==n
        def answer(n):
            def respond():
                dlg=W.QApplication.activeModalWidget()
                if isinstance(dlg,W.QInputDialog):
                    if isinstance(n,str):dlg.setTextValue(n)
                    else:dlg.setDoubleValue(n)
                    dlg.accept()
            C.QTimer.singleShot(180,respond)
        def setup(pairs):
            w.dirty=False;w.new()
            s=M.sketch(w.d)
            for a,b in pairs:s.addGeometry(Part.LineSegment(A.Vector(*a),A.Vector(*b)),False)
            w.d.recompute();w.changed(s);v.view('top')
            return s
        s=setup([((0,0),(100,0)),((20,-10),(20,10)),((70,-10),(70,10))])
        tool('Trim');click(45,0);assert abs(s.Shape.Length-90)<.01
        print('PASS Trim')
        pairs=[((0,0),(70,0)),((0,20),(70,40))]
        for op in ['Parallel','Angle','Gap']:
            s=setup(pairs)
            tool(op);click(2,0)
            if op!='Parallel':answer(35)
            click(2,.57+20)
            assert not w.pencil.active and s.ConstraintCount==1 and s.solve()==0,op
            print('PASS',op,s.Constraints[0].Type)
        w.dirty=False;w.new()
        s=K.build(w.d,None,None,[((0,0),(60,0),None),((60,0),(60,40),(82,20))])
        w.changed(s);tool('Tangent');click(30,0);click(82,20)
        assert s.Constraints[-1].Type=='Tangent'
        print('PASS tangent')
        w.dirty=False;w.new();s=M.sketch(w.d);M.profile(s,'box',(100,60));w.changed(s)
        for op,n in [('Offset',5),('Mirror','Y')]:
            w.pick(s.Name);answer(n);w.buttons[op].click()
            assert w.item()!=s and w.item().Shape.Wires[0].isClosed()
            print('PASS',op,w.item().Shape.BoundBox)
        w.dirty=False;w.new()
        print('BLANK',w.d.Label,v.size())
        w.buttons['Line'].click()
        click(.3,.3);click(100,1)
        w.buttons['Arc'].click()
        click(101,60);click(125,30)
        w.buttons['Line'].click()
        click(0,60)
        T.mouseMove(v,pos((1,1,0)),20)
        shot('tools-sketch')
        click(1,1)
        s=w.item()
        assert s.GeometryCount==4 and s.Shape.Wires[0].isClosed()
        cs=[c.Type for c in s.Constraints]
        print('AUTO',cs)
        assert cs.count('Horizontal')==2 and 'Vertical' in cs and cs.count('Coincident')>=4
        dim(s,0,115);dim(s,1,40)
        assert len(v.notes.labels)==4
        shot('dimensions')
        w.ribbon(0);estimate=preview(False,18,True)
        assert abs(estimate-w.item().Shape.Volume)<.01
        print('PASS extrude',estimate)
        face('top')
        s=drawCircle()
        dim(s,0,22)
        w.ribbon(0);volume=preview(True,12,True,True)
        assert abs(volume-(estimate-121*math.pi*18))<.01
        print('PASS cut',volume)
        fn=root/'Dimensioned.FCStd'
        w.d.saveAs(str(fn));w.dirty=False;w.new();w.load(fn,True)
        assert abs(w.d.Pocket.Shape.Volume-volume)<.01
        print('PASS reopen')
        w.pick('Sketch');dim(w.d.Sketch,0,118)
        assert abs(w.d.Pocket.Shape.Volume-volume)>.01 and w.d.Pocket.Shape.isValid()
        print('PASS linked update',w.d.Pocket.Shape.Volume)
        w.dirty=False;w.new();w.load(fn,True)
        w.ribbon(1);w.pick('Sketch');v.view('iso')
        shot('tools-result')
        print('PASS END')
    except Exception:
        traceback.print_exc()
    finally:w.testing=False
