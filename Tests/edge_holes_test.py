"""Drive the default rectangle and edge offsets from the UI."""
from PySide6 import QtCore as C,QtWidgets as W,QtTest
import model as M
import traceback
Q=C.Qt
T=QtTest.QTest

def run(w):
    v=w.v
    def point(x,y):
        u,t=v.notes.project((x,y,0))
        return C.QPoint(round(u),round(v.height()-1-t))
    def click(name):
        W.QApplication.processEvents()
        T.mouseClick(w.buttons[name],Q.LeftButton)
    def draw(name,a,b):
        click(name)
        T.mousePress(v,Q.LeftButton,Q.NoModifier,point(*a))
        T.mouseMove(v,point(*b),30)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,point(*b))
        T.qWait(120)
    def fields(s):
        return {s.Constraints[i].Name for i in w.inputs}
    try:
        w.new()
        T.qWait(180)
        assert w.planes.currentIndex()==0 and w.pencil.snap
        draw('Rectangle',(0,0),(200,100))
        s=w.item()
        assert w.editing()==s and w.tab==1
        assert fields(s)=={'Width','Height','X','Y'}
        for x in (25,175):
            for y in (20,80):draw('Circle',(x,y),(x+4,y))
        assert s.GeometryCount==8
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,point(29,20))
        assert fields(s)=={'CenterX','CenterY','Diameter'}
        # Previous controls are hidden and queued for deferred deletion.
        T.qWait(150)
        link,=[b for b in w.inspector.findChildren(W.QPushButton,'LinkHole') if b.isVisible()]
        T.mouseClick(link,Q.LeftButton)
        T.qWait(150)
        assert fields(s)=={'EdgeLeft','EdgeBottom','Diameter'}
        print('PASS individual link from properties')
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,point(179,80))
        assert fields(s)=={'CenterX4','CenterY4','Diameter4'}
        def choose():
            m=W.QApplication.activePopupWidget()
            if m:T.mouseClick(m,Q.LeftButton,Q.NoModifier,m.actionGeometry(m.actions()[5]).center())
        C.QTimer.singleShot(250,choose)
        click('Modify')
        T.qWait(200)
        assert fields(s)=={'EdgeRight2','EdgeTop2','Diameter4'},fields(s)
        assert s.DoF==0
        from pathlib import Path
        from PySide6 import QtGui as G
        v.draw();T.qWait(250)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(Path(__file__).parent/'EdgeHoles.png'))
        print('PASS linked four holes from menu')
        click('Finish')
        w.solid(False,10)
        M.resize(s,8,300)
        assert abs(s.getPoint(7,3).x-275)<1e-5
        assert abs(w.d.Body.Shape.Volume-297989.3807)<.001
        print('PASS width change after extrusion')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
