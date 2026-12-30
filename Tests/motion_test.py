"""Drag a model and drive two nested relations from a single editor."""
from pathlib import Path
import traceback
from PySide6 import QtCore as C, QtWidgets as W, QtTest, QtGui as G
import axis_engine as X
import face_mate as F
import model as M
import body_ops as B

T = QtTest.QTest
root = Path(__file__).parent


def run(w):
    try:
        w.new()
        hub, shaft, _ = X.fixture(w.d)
        m = F.apply(X.cyl(hub,7), X.cyl(shaft,6), [0]*4, concentric=True)
        s = M.sketch(w.d, body=B.new(w.d))
        M.profile(s, 'box', (26,14))
        cap = M.solid(s, False, 5)
        def face(obj, z):
            return obj, next('Face%d'%i for i,f in enumerate(obj.Shape.Faces,1)
                             if f.normalAt(0,0).z*z > .999)
        top = F.apply(face(m,1), face(cap,-1), [0]*4)
        w.changed(m)
        w.v.view('iso')
        w.ribbon(6)
        errors = []

        def interact():
            dlg = W.QApplication.activeModalWidget()
            try:
                assert dlg.ok.isEnabled(), dlg.info.text()
                surface = dlg.surface
                v = w.v
                def drag(z, shift, offset):
                    v.r.SetWorldPoint(50,50,z,1)
                    v.r.WorldToDisplay()
                    x,y,_ = v.r.GetDisplayPoint()
                    scale = v.devicePixelRatioF()
                    pos = C.QPoint(round(x/scale),round((v.GetRenderWindow().GetSize()[1]-1-y)/scale))
                    assert surface.rect().contains(pos)
                    assert W.QApplication.widgetAt(surface.mapToGlobal(pos)) == surface
                    T.mousePress(surface,C.Qt.LeftButton,C.Qt.ShiftModifier if shift else C.Qt.NoModifier,pos)
                    assert surface.start is not None
                    T.mouseMove(surface,pos+offset,60)
                    T.mouseRelease(surface,C.Qt.LeftButton,pos=pos+offset)
                drag(39,False,C.QPoint(0,-20))
                travel = dlg.values[1].value()
                assert travel>0, travel
                drag(39+travel,True,C.QPoint(60,0))
                assert dlg.values[0].value()==30
                dlg.values[1].setValue(4)
                dlg.other.setCurrentIndex(1)
                dlg.second[1].setValue(3)
                assert dlg.ok.isEnabled(),dlg.info.text()
                T.qWait(200)
                im = w.grab()
                p = G.QPainter(im)
                p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
                p.drawPixmap(dlg.mapToGlobal(C.QPoint())-w.mapToGlobal(C.QPoint()),dlg.grab())
                p.end()
                assert im.save(str(root/'Motion32.png'))
                T.mouseClick(dlg.ok,C.Qt.LeftButton)
                assert not dlg.isVisible(),dlg.info.text()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:
                    dlg.reject()
        C.QTimer.singleShot(600,interact)
        T.mouseClick(w.buttons['Drive joint'],C.Qt.LeftButton)
        assert not errors,errors
        assert abs(top.Shape.BoundBox.ZMax-46)<1e-5
        path = root/'Motion32.FCStd'
        w.d.saveAs(str(path))
        w.dirty = False
        w.new()
        w.load(path,True)
        assert w.d.AxisMate.Twist==30 and w.d.AxisMate.Gap==4 and w.d.FaceMate.Gap==3
        print('PASS drag model, shift drag, two joints and reopen')
        print('PASS END')
    except Exception:
        traceback.print_exc()
    finally:
        w.testing = False
