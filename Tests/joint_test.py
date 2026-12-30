"""Qt acceptance in the desktop test harness."""
import traceback
from pathlib import Path
import FreeCAD as A
from PySide6 import QtCore as C, QtWidgets as W, QtTest, QtGui as G
import joint_preview

T = QtTest.QTest


def run(w):
    try:
        w.dirty = False
        w.load(Path(__file__).with_name('Axle29.FCStd'), True)
        w.pick(w.d.AxisMate.Name)
        w.ribbon(6)
        original = w.d.AxisMate.Placement
        docs = set(A.listDocuments())
        dirty = w.dirty
        errors = []

        def interact():
            dlg = W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                assert isinstance(dlg, joint_preview.Motion)
                for i, case in enumerate(('Selected', 'Wheel', 'Hinge', 'Drawer')):
                    dlg.choice.setCurrentIndex(i)
                    assert dlg.choice.currentData() == case
                    assert dlg.doc and w.v.solidPreview, dlg.info.text()
                    before = dlg.doc.Follower.Placement
                    if dlg.angle.isEnabled():
                        dlg.angle.setValue(45)
                    if dlg.travel.isEnabled():
                        dlg.travel.setValue(8)
                    T.qWait(200)
                    assert w.v.solidPreview and not A.GuiUp, dlg.info.text()
                    assert not before.isSame(dlg.doc.Follower.Placement, 1e-5)
                    if case == 'Selected':
                        assert abs(dlg.doc.Follower.Shape.BoundBox.Center.z-7)<1e-5
                    if case == 'Wheel':
                        im = w.grab()
                        p = G.QPainter(im)
                        p.drawPixmap(w.v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(w.v.winId())))
                        p.drawPixmap(dlg.mapToGlobal(C.QPoint())-w.mapToGlobal(C.QPoint()), dlg.grab())
                        p.end()
                        assert im.save(str(Path(__file__).with_name('Motion30.png')))
                    print('PASS', case)
            except Exception:
                errors.append(traceback.format_exc())
            finally:
                if dlg:
                    dlg.reject()
        C.QTimer.singleShot(350, interact)
        T.mouseClick(w.buttons['Joint preview'], C.Qt.LeftButton)
        assert not errors, errors
        assert set(A.listDocuments()) == docs and A.ActiveDocument == w.d
        assert w.dirty == dirty and not w.v.solidPreview
        assert w.d.AxisMate.Placement.isSame(original, 1e-6)
        print('PASS END')
    except Exception:
        traceback.print_exc()
    finally:
        w.testing = False
