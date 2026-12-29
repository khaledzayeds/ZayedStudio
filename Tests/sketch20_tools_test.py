"""Exercise the Modify menu, linked face and Smart Dimension by selection."""
from PySide6 import QtCore as C,QtWidgets as W,QtTest
import FreeCAD as A, Part, model as M
import traceback
T=QtTest.QTest;Q=C.Qt

def run(w):
    v=w.v
    def pos(x,y,z=0):
        a,b=v.notes.project((x,y,z))
        return C.QPoint(round(a),round(v.height()-1-b))
    def click(x,y,ctrl=False):
        T.mouseClick(v,Q.LeftButton,Q.ControlModifier if ctrl else Q.NoModifier,pos(x,y))
    def modify(idx):
        def choose():
            m=W.QApplication.activePopupWidget()
            if m:T.mouseClick(m,Q.LeftButton,Q.NoModifier,m.actionGeometry(m.actions()[idx]).center())
        C.QTimer.singleShot(250,choose)
        w.buttons['Modify'].click()
    def value(n):
        def accept():
            dlg=W.QApplication.activeModalWidget()
            if isinstance(dlg,W.QInputDialog):dlg.setDoubleValue(n);dlg.accept()
            elif dlg:dlg.reject()
        C.QTimer.singleShot(350,accept)
    try:
        for idx in (0,1):
            w.dirty=False;w.new();T.qWait(150)
            w.buttons['Rectangle'].click()
            T.mousePress(v,Q.LeftButton,Q.NoModifier,pos(0,0))
            T.mouseRelease(v,Q.LeftButton,Q.NoModifier,pos(120,80))
            s=w.item()
            modify(idx)
            assert w.pencil.active
            T.mouseMove(v,pos(115,0),40)
            value(6)
            click(115,0)
            assert not w.pencil.active and s.DoF==0 and any(c.Type=='Radius' and c.Value==6 for c in s.Constraints)
            assert s.Shape.Wires[0].isClosed()
            print('PASS corner',idx,flush=True)
        w.solid(False,12)
        v.view('top')
        click(50,40)
        assert w.face
        modify(4)
        linked=w.item()
        assert linked.ExternalGeometry and len(linked.Shape.Edges)==5
        w.solid(False,8)
        assert abs(w.item().Shape.Volume-(120*80-18)*20)<.001
        print('PASS converted chamfered face and extruded',flush=True)
        w.dirty=False;w.new()
        s=M.sketch(w.d)
        for y in (0,25):
            s.addGeometry(Part.LineSegment(A.Vector(0,y,0),A.Vector(100,y,0)),False)
        w.d.recompute();w.changed(s);w.editSketch()
        click(30,0);click(30,25,True)
        assert len(v.notes.selected)==2
        value(31)
        w.buttons['Smart Dimension'].click()
        assert any(c.Name.startswith('NormalGap') and abs(c.Value-31)<1e-6 for c in s.Constraints)
        print('PASS Ctrl + Smart Dimension')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
