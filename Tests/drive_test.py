"""Exercise the drive dialog on a legacy concentric assembly."""
from pathlib import Path
import traceback
from PySide6 import QtCore as C, QtWidgets as W, QtTest, QtGui as G
import drive_ui
import FreeCAD as A

T = QtTest.QTest
root = Path(__file__).parent


def run(w):
    try:
        w.dirty = False
        w.load(root/'Axle29.FCStd',True)
        w.pick(w.d.AxisMate.Name)
        w.ribbon(6)
        errors = []

        def interact():
            dlg = W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                assert isinstance(dlg,drive_ui.Drive)
                assert dlg.ok.isEnabled(),dlg.info.text()
                for field, value in zip(dlg.limits,[-60,60,-10,10]):
                    field.setValue(value)
                dlg.values[1].setValue(11)
                assert not dlg.ok.isEnabled()
                dlg.values[1].setValue(0)
                slider = dlg.bars[1]
                start = slider.rect().center()
                T.mousePress(slider,C.Qt.LeftButton,pos=start)
                T.mouseMove(slider,start+C.QPoint(45,0),50)
                T.mouseRelease(slider,C.Qt.LeftButton,pos=start+C.QPoint(45,0))
                assert dlg.values[1].value()>0,dlg.values[1].value()
                dlg.values[1].setValue(6)
                dlg.values[0].setValue(45)
                assert dlg.ok.isEnabled() and w.v.solidPreview,dlg.info.text()
                T.qWait(250)
                im = w.grab()
                p = G.QPainter(im)
                p.drawPixmap(w.v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(w.v.winId())))
                p.drawPixmap(dlg.mapToGlobal(C.QPoint())-w.mapToGlobal(C.QPoint()),dlg.grab())
                p.end()
                assert im.save(str(root/'Drive31.png'))
                T.mouseClick(dlg.ok,C.Qt.LeftButton)
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:
                    dlg.reject()
        C.QTimer.singleShot(300,interact)
        T.mouseClick(w.buttons['Drive joint'],C.Qt.LeftButton)
        assert not errors, errors
        assert A.ActiveDocument==w.d and w.dirty
        obj = w.d.AxisMate
        assert obj.Gap==6 and obj.Twist==45 and abs(obj.Shape.BoundBox.Center.z-10)<1e-5
        path = root/'Drive31.FCStd'
        w.d.saveAs(str(path))
        w.dirty = False
        w.new()
        w.load(path,True)
        assert w.d.AxisMate.DriveType=='Cylindrical'
        assert w.d.AxisMate.DriveLimits==[-60,60,-10,10]
        assert w.d.AxisMate.Gap==6 and w.d.AxisMate.Twist==45
        print('PASS drag, limits, apply, save, reopen')
        print('PASS END')
    except Exception:
        traceback.print_exc()
    finally:
        w.testing = False
