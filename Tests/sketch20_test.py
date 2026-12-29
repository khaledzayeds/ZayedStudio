"""Real Qt pointer/keyboard actions starting in a blank standalone document."""
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import model as M,traceback
from pathlib import Path
T=QtTest.QTest
Q=C.Qt
def run(w):
    v=w.v
    def click(b):
        W.QApplication.processEvents()
        T.mouseClick(b,Q.LeftButton)
    def point(x,y):
        u,t=v.notes.project((x,y,0))
        return C.QPoint(round(u),round(v.height()-1-t))
    def pick(x,y,ctrl=False):
        T.mouseClick(v,Q.LeftButton,Q.ControlModifier if ctrl else Q.NoModifier,point(x,y))
    def enter(mode,x,y,first,second=None):
        click(w.buttons[mode])
        pick(x,y)
        T.mouseMove(v,point(x+20,y+10),40)
        T.keyClicks(v,str(first))
        if second is not None:
            T.keyClick(v,Q.Key_Tab)
            T.keyClicks(v,str(second))
        assert v.numeric.label.isVisible(),(mode,v.mode,v.numeric.values)
        print('INPUT',v.numeric.label.text(),flush=True)
        T.keyClick(v,Q.Key_Return)
        T.qWait(160)
    def shot():
        v.draw();T.qWait(220)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(Path(__file__).parent/'Sketch20.png'))
    try:
        w.new();T.qWait(200)
        enter('Rectangle',0,0,200,100)
        s=w.item()
        assert s and abs(s.Shape.BoundBox.XLength-200)<1e-6 and abs(s.Shape.BoundBox.YLength-100)<1e-6
        enter('Circle',25,20,8.5)
        enter('Circle',175,80,8.5)
        assert s.GeometryCount==6 and abs(s.Geometry[5].Radius-4.25)<1e-6
        print('PASS decimal input and single sketch',flush=True)
        pick(29.25,20);pick(179.25,80,True)
        assert set(v.notes.selected)=={4,5},v.notes.selected
        shot()
        T.keyClick(v,Q.Key_Delete)
        assert s.GeometryCount==4
        T.keyClick(v,Q.Key_Z,Q.ControlModifier)
        assert s.GeometryCount==6
        w.pick(s.Name);w.editSketch()
        a=point(10,90);b=point(190,10)
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,b,60)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
        assert set(v.notes.selected)=={4,5},v.notes.selected
        print('PASS Ctrl, delete, undo and window selection',flush=True)
        w.dirty=False;w.new();T.qWait(150)
        enter('Line',0,0,80,30)
        click(w.buttons['Finish'])
        s=w.item()
        assert abs(s.Geometry[0].length()-80)<.001 and abs(s.Geometry[0].EndPoint.y-40)<.001
        assert any(c.Type=='Angle' for c in s.Constraints)
        print('PASS typed line and angle')
        print('PASS END',flush=True)
    except Exception:traceback.print_exc()
    finally:w.testing=False
