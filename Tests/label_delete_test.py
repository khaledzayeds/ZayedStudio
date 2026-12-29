"""Drag a constraint label and delete two other holes in the desktop."""
from PySide6 import QtCore as C, QtTest
import model as M, foundation as F, sketch_ops as X, direct_edit as E
import traceback, tempfile
from pathlib import Path
T=QtTest.QTest
Q=C.Qt

def run(w):
    try:
        w.new()
        v=w.v
        s=M.sketch(w.d)
        F.append(s,'Rectangle',(0,0),(200,100))
        for x in (25,80,175):F.append(s,'Circle',(x,20),(x+5,20))
        X.check(s)
        X.link_holes(s)
        w.changed(s)
        w.editSketch()
        v.view('top')
        T.qWait(200)
        def xy(p):return C.QPoint(round(p[0]),round(v.height()-1-p[1]))
        def key():return -1-next(i for i,c in enumerate(s.Constraints) if c.Name=='EdgeRight')
        def label():return xy(next((x,y) for k,x,y,h in v.notes.labels if k==key()))
        a=label()
        dest=a+C.QPoint(-30,-40)
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,dest,25)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,dest)
        assert (label()-dest).manhattanLength()<4
        before=E.slots(s)
        assert str(key()) in before
        for x,mods in [(30,Q.NoModifier),(85,Q.ControlModifier)]:
            T.mouseClick(v,Q.LeftButton,mods,xy(v.notes.project((x,20,0))))
        assert len(v.notes.selected)==2
        T.keyClick(v,Q.Key_Delete)
        assert s.GeometryCount==5 and (label()-dest).manhattanLength()<4
        after=E.slots(s)
        assert after!=before and list(after.values())==list(before.values())
        print('PASS moved edge dimension stayed in place after batch Delete')
        T.keyClick(v,Q.Key_Z,Q.ControlModifier)
        assert s.GeometryCount==7 and E.slots(s)==before
        w.history(True)
        assert E.slots(s)==after
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'Label.FCStd'
            w.d.saveAs(str(path))
            w.dirty=False
            w.new()
            w.load(path)
            assert E.slots(w.d.Sketch)==after
            w.new()
        print('PASS undo redo and reopen')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
