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
    try:
        import model as M, wood, wood_bend as B
        w.load(root/'Wood-Bend.FCStd',True)
        w.ribbon(4)
        w.pick('WoodBend')
        first=w.item()
        errors=[]
        def xy(x,y):
            u,z=v.notes.project((x,y,5))
            return C.QPoint(round(u),round(v.height()-1-z))
        def enter(angle,radius,tilt=None):
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                if tilt is not None:assert abs(dlg.axis.value()-tilt)<1,dlg.axis.value()
                dlg.angle.setValue(angle)
                dlg.radius.setValue(radius)
                T.qWait(300)
                assert dlg.apply.isEnabled(),dlg.info.text()
                assert v.solidPreview
                dlg.apply.click()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        def add(a,b,angle,radius,tilt):
            w.buttons['Add bend'].click()
            assert v.mode=='BendLine' and len(v.solidPreview)>=3,len(v.solidPreview)
            m,n=xy(*a),xy(*b)
            T.mousePress(v,Q.LeftButton,Q.NoModifier,m)
            T.mouseMove(v,n,25)
            C.QTimer.singleShot(200,lambda:enter(angle,radius,tilt))
            T.mouseRelease(v,Q.LeftButton,Q.NoModifier,n)
            assert not errors,errors
        add((50,10),(30,110),-55,10,11.31)
        first,second=B.features(w.d)
        assert second.Previous==first
        print('PASS legacy feature + oblique mouse drag',B.spec(second),flush=True)
        add((185,10),(185,110),35,7,0)
        first,second,last=B.features(w.d)
        keep=B.spec(second),B.spec(last)
        assert last.Shape.isValid()
        print('PASS third bend',flush=True)
        def pick(o):
            T.mouseClick(w.tree.viewport(),Q.LeftButton,Q.NoModifier,w.tree.visualItemRect(w.nodes[o.Name]).center())
            assert w.item()==o
        pick(first)
        C.QTimer.singleShot(200,lambda:enter(65,13))
        w.buttons['Wood Bend'].click()
        assert not errors,errors
        assert first.BendAngle==65 and keep==(B.spec(second),B.spec(last))
        pick(second)
        w.bend(True,second)
        assert [k.Flat for k in B.features(w.d)]==[False,True,False]
        w.buttons['Unfold'].click()
        assert all(k.Flat for k in B.features(w.d))
        assert abs(last.Shape.Volume-first.Source.Shape.Volume)<1e-4
        shot('Multi-Flat')
        w.buttons['Fold'].click()
        assert not any(k.Flat for k in B.features(w.d))
        assert last.Shape.isValid()
        print('PASS tree edit, partial unfold, full unfold and fold',flush=True)
        w.dirty=False
        w.load(root/'Multi-Bend.FCStd',True)
        w.ribbon(4)
        w.pick('WoodBend001')
        v.view('iso')
        shot('Multi-Bend')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
