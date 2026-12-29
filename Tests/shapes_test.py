"""End-to-end pointer input and native Qt dialogs."""
from PySide6 import QtCore as C, QtTest, QtGui as G, QtWidgets as W
from pathlib import Path
import traceback, math
import sketch_shapes as S
T=QtTest.QTest
Q=C.Qt

def run(w):
    v=w.v
    def click(name):
        T.qWait(100)
        T.mouseClick(w.buttons[name],Q.LeftButton)
        T.qWait(100)
    def xy(p):return C.QPoint(round(p[0]),round(v.height()-1-p[1]))
    def pos(x,y):return xy(v.notes.project((x,y,0)))
    def pick(x,y):
        T.mouseMove(v,pos(x,y),25)
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,pos(x,y))
    def shot(name):
        v.draw();T.qWait(250)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(Path(__file__).parent/(name+'.png')))
    def pattern(kind,n,x,y,cancel=False):
        def enter():
            dlg=W.QApplication.activeModalWidget()
            if not dlg:return
            try:
                dlg.findChild(W.QSpinBox,'Count').setValue(n)
                for name,value in [('X',x),('Y',y)]:dlg.findChild(W.QDoubleSpinBox,name).setValue(value)
                box=dlg.findChild(W.QDialogButtonBox)
                T.mouseClick(box.button(W.QDialogButtonBox.Cancel if cancel else W.QDialogButtonBox.Ok),Q.LeftButton)
            except Exception:
                traceback.print_exc()
                dlg.reject()
        C.QTimer.singleShot(400,enter)
        click(kind+' Pattern')
    try:
        w.new()
        T.qWait(250)
        for i,kind in enumerate(S.CURVES):
            click(kind)
            for x,y in [(0,0),(20,45),(60,40),(80,0)]:pick(x+100*i,y)
            T.keyClick(v,Q.Key_Return)
            T.qWait(200)
            s=w.item()
            assert s.GeometryCount==i+1 and w.editing()
            a=xy(next(pt for idx,j,pt in v.notes.handles if idx==i and j==-2))
            before=s.Geometry[i].getPole(2)
            b=a+C.QPoint(13,23)
            T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
            T.mouseMove(v,b,35)
            T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
            T.qWait(150)
            assert (s.Geometry[i].getPole(2)-before).Length>1
            print('PASS draw and drag',kind)
        shot('Curves23')
        w.dirty=False
        w.new()
        click('Circle')
        pick(60,30);pick(65,30)
        s=w.item()
        assert s.GeometryCount==1
        T.qWait(300)
        assert abs(s.Geometry[0].Radius-5)<.001,s.Geometry[0].Radius
        pick(65,30)
        assert list(v.notes.selected)==[0]
        pattern('Circular',6,30,30,True)
        assert s.GeometryCount==1
        pattern('Circular',6,30,30)
        assert s.GeometryCount==6 and len(S.groups(s))==1
        shot('Circular23')
        print('PASS circular preview cancel and apply')
        T.keyClick(v,Q.Key_Z,Q.ControlModifier)
        T.qWait(150)
        assert s.GeometryCount==1
        if not w.editing():w.editSketch()
        pick(65,30)
        pattern('Linear',4,25,10)
        assert s.GeometryCount==4 and (s.Geometry[3].Location.x-135)**2<.001
        print('PASS linear and undo')
        w.dirty=False
        w.new()
        click('Spline')
        for pt in [(0,0),(50,50),(100,0),(50,-40),(0,0)]:pick(*pt)
        T.qWait(200)
        assert w.item().Shape.Wires[0].isClosed()
        w.solid(False,10)
        assert w.item().Shape.Volume>100
        print('PASS closed spline extruded',w.item().Shape.Volume)
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
