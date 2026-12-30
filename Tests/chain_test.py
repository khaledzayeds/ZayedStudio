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
        print('BLANK',w.d.Label,v.size())
        w.buttons['Line'].click()
        click(.3,.3);click(100,1)
        w.buttons['Arc'].click()
        click(101,60);click(125,30)
        w.buttons['Line'].click()
        click(0,60)
        T.mouseMove(v,pos((1,1,0)),20)
        shot('chain-sketch')
        click(1,1)
        s=w.item()
        assert s.GeometryCount==4 and s.Shape.Wires[0].isClosed()
        cs=[c.Type for c in s.Constraints]
        print('AUTO',cs)
        assert cs.count('Horizontal')==2 and 'Vertical' in cs and cs.count('Coincident')>=4
        dim(s,0,115);dim(s,1,40)
        w.ribbon(0);estimate=preview(False,18,True)
        assert abs(estimate-w.item().Shape.Volume)<.01
        print('PASS extrude',estimate)
        face('top')
        s=drawCircle()
        dim(s,0,22)
        w.ribbon(0);volume=preview(True,12,True,True)
        assert abs(volume-(estimate-121*math.pi*18))<.01
        print('PASS cut',volume)
        fn=root/'Arc-Part.FCStd'
        w.d.saveAs(str(fn));w.dirty=False;w.new();w.load(fn,True)
        assert abs(w.d.Pocket.Shape.Volume-volume)<.01
        print('PASS reopen')
        w.pick('Sketch');dim(w.d.Sketch,0,118)
        assert abs(w.d.Pocket.Shape.Volume-volume)>.01 and w.d.Pocket.Shape.isValid()
        print('PASS linked update',w.d.Pocket.Shape.Volume)
        w.dirty=False;w.new();w.load(fn,True)
        w.ribbon(1);w.pick('Sketch');v.view('iso')
        shot('chain-result')
        print('PASS END')
    except Exception:
        traceback.print_exc()
    finally:w.testing=False
