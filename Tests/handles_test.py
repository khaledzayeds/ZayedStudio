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
    try:
        import model as M, sketch_chain as K, direct_edit as E
        w.new();T.qWait(180)
        n=v.notes
        def xy(p):return C.QPoint(round(p[0]),round(v.height()-1-p[1]))
        def label(i):return xy(next((x,y) for k,x,y,h in n.labels if k==i))
        def double(i,val):
            errors=[]
            def enter():
                dlg=W.QApplication.activeModalWidget()
                try:
                    assert isinstance(dlg,W.QInputDialog),str(dlg)
                    dlg.setDoubleValue(val);dlg.accept()
                except Exception:
                    errors.append(traceback.format_exc())
                    if dlg:dlg.reject()
            C.QTimer.singleShot(160,enter)
            T.mouseDClick(v,Q.LeftButton,Q.NoModifier,label(i))
            assert not errors,errors
            assert abs(K.measure(w.item(),i)[1]-val)<.001,(i,val,K.measure(w.item(),i))
        p=[(0,0),(100,0),(100,55),(0,55),(0,0)]
        s=K.build(w.d,None,None,[(a,b,None) for a,b in zip(p,p[1:])])
        w.changed(s);v.view('top')
        assert s.DoF==2 and n.status=='free',(s.DoF,n.status)
        def corner():return xy(n.project(tuple(s.getPoint(1,2))))
        start=corner()
        drag(start,start+C.QPoint(54,-35))
        print('DRAG',s.getPoint(1,2),s.DoF)
        assert s.getPoint(1,2).x>110 and s.getPoint(1,2).y>60
        shot('under-defined')
        double(0,130);assert s.DoF==1
        double(1,70);assert s.DoF==0 and n.status=='fixed'
        print('PASS double click 130 x 70 and Fully Defined')
        drag(corner(),corner()+C.QPoint(35,30))
        assert abs(s.getPoint(1,2).x-130)<.001 and abs(s.getPoint(1,2).y-70)<.001
        a=label(0);dest=a+C.QPoint(45,-36)
        drag(a,dest)
        print('LABEL',a,dest,label(0),E.slots(s))
        assert (label(0)-dest).manhattanLength()<4
        assert abs(s.Shape.Length-400)<.01
        assert E.slots(s)
        path=root/'Fully-Defined.FCStd'
        w.d.saveAs(str(path));w.dirty=False;w.new();w.load(path,True)
        s=w.d.Sketch;w.pick('Sketch');v.view('top')
        print('REOPEN',E.slots(s),s.DoF,n.status)
        assert E.slots(s) and n.status=='fixed'
        shot('fully-defined')
        w.solid(False,15);assert abs(w.item().Shape.Volume-136500)<.01
        w.pick('Sketch');double(0,142)
        assert abs(w.d.Pad.Shape.Volume-142*70*15)<.01
        print('PASS save reopen and linked pad update')
        w.dirty=False;w.load(root/'Dimensioned.FCStd',True);w.pick('Sketch')
        w.align(w.item())
        before=w.d.Pocket.Shape.Volume
        double(1,43)
        assert abs(w.d.Pocket.Shape.Volume-before)>.01
        print('PASS radius updates linked pocket')
        w.dirty=False;w.load(path,True);w.ribbon(1);w.pick('Sketch');w.align(w.item())
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
