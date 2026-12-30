"""Exercise a wheel bore and an axle created in perpendicular planes."""
from pathlib import Path
from unittest.mock import patch
import traceback
import Part
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import axis_engine,model as M,face_mate as F
root=Path(__file__).parent
T=QtTest.QTest
def run(w):
    try:
        w.new()
        hub,pin,hole=axis_engine.fixture(w.d)
        w.changed(hub);w.v.view('iso');w.ribbon(6)
        def place(edit):
            errors=[]
            def click():
                dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
                try:
                    assert dlg.axis and dlg.ok.isEnabled(),dlg.info.text()
                    assert '14.000' in dlg.faces[0].currentText() and '12.000' in dlg.faces[1].currentText()
                    dlg.values[0].setValue(-5 if edit else 4)
                    dlg.values[1].setValue(30)
                    if edit:T.mouseClick(dlg.flip,C.Qt.LeftButton,pos=C.QPoint(9,10))
                    T.qWait(160)
                    assert dlg.ok.isEnabled() and w.v.solidPreview
                    T.mouseClick(dlg.ok,C.Qt.LeftButton)
                except Exception:
                    errors.append(traceback.format_exc())
                    if dlg:dlg.reject()
            C.QTimer.singleShot(300,click)
            btn=next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()=='Edit mate') if edit else w.buttons['Concentric']
            T.mouseClick(btn,C.Qt.LeftButton)
            assert not errors,errors
            obj=w.item()
            assert F.axial(obj) and obj.ReverseAxis==edit
            assert abs(obj.Shape.BoundBox.Center.z-(-1 if edit else 8))<1e-5
        place(False)
        place(True)
        M.resize(hole,0,54)
        obj=w.d.AxisMate
        assert abs(obj.Shape.BoundBox.Center.x-54)<1e-5
        w.changed(obj);w.v.view('iso');T.qWait(400)
        assert len(w.v.scene)==2
        im=w.grab();p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(root/'Axle29.png'))
        path=root/'Axle29.FCStd'
        w.d.saveAs(str(path))
        step=str(root/'Axle29.step')
        with patch.object(w,'output',return_value=step):w.export('STEP')
        assert len(Part.read(step).Solids)==2
        w.dirty=False;w.new();w.load(path,True)
        assert len(w.v.scene)==2 and w.d.AxisMate.ReverseAxis
        print('PASS axial edit, reverse, resize, STEP, reopen')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
