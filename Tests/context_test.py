"""Start blank, draw, project a face across bodies, extrude and insert STEP."""
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import traceback

root=Path(__file__).parent
T=QtTest.QTest
Q=C.Qt


def run(w):
    errors=[]
    def click(b):
        W.QApplication.processEvents()
        assert b.isVisible() and b.isEnabled(), b.text()
        T.mouseClick(b,Q.LeftButton)
    def point(x,y,z=0):
        a,b=w.v.notes.project((x,y,z))
        return C.QPoint(round(a),round(w.v.height()-1-b))
    def modal(name,fill):
        def act():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                fill(dlg)
                assert not dlg.isVisible()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(350,act)
        click(w.buttons[name])
        assert not errors,errors
    def depth(dlg):
        dlg.length.setValue(3)
        T.qWait(350)
        assert dlg.ok.isEnabled(),dlg.info.text()
        click(dlg.ok)
    def insert(dlg):
        dlg.findChildren(W.QDoubleSpinBox)[0].setValue(180)
        click(next(b for b in dlg.findChildren(W.QPushButton) if b.text()=='Insert'))
    try:
        w.new()
        w.ribbon(1)
        w.planes.setCurrentIndex(1)
        click(w.buttons['Rectangle'])
        T.mousePress(w.v,Q.LeftButton,Q.NoModifier,point(0,0))
        T.mouseMove(w.v,point(110,60),40)
        T.mouseRelease(w.v,Q.LeftButton,Q.NoModifier,point(110,60))
        click(w.buttons['Finish'])
        modal('Extrude',depth)
        w.v.view('top')
        T.qWait(250)
        T.mouseClick(w.v,Q.LeftButton,Q.NoModifier,point(30,25,3))
        assert w.face
        W.QApplication.processEvents()
        click(next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()=='Convert face'))
        assert w.editing() and len(w.item().Shape.Wires)==1
        click(w.buttons['Finish'])
        modal('Extrude',depth)
        assert abs(w.d.Pad001.Shape.Volume-w.d.Pad.Shape.Volume)<1e-5
        assert abs(w.d.Pad001.Shape.BoundBox.ZMin-3)<1e-5
        file=root/'Imported34.step'
        w.d.Pad.Shape.exportStep(str(file))
        w.ribbon(6)
        with patch.object(W.QFileDialog,'getOpenFileName',return_value=(str(file),'')):
            modal('Insert part',insert)
        assert len(w.v.scene)==3,len(w.v.scene)
        assert w.d.Component.Shape.BoundBox.XMin>170
        w.v.view('iso')
        T.qWait(400)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(root/'Context34.png'))
        file=root/'Context34.FCStd'
        w.d.saveAs(str(file))
        w.dirty=False
        w.new()
        w.load(file,True)
        assert len(w.v.scene)==3
        print('PASS END')
    except Exception:
        traceback.print_exc()
    finally:w.testing=False
