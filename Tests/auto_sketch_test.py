"""Exercise the default workflow without opening the plane selector."""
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
        for i,(x,y) in enumerate([(25,20),(175,80)],4):
            draw('Circle',(x,y),(x+4,y))
            assert w.editing()==s and s.GeometryCount==i+1
            p=s.getPoint(i,3)
            assert abs(p.x-x)<1e-6 and abs(p.y-y)<1e-6 and abs(s.Geometry[i].Radius-4)<1e-6
        assert fields(s)=={'CenterX2','CenterY2','Diameter2'}
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,point(29,20))
        assert fields(s)=={'CenterX','CenterY','Diameter'}
        assert len([o for o in w.d.Objects if o.TypeId==M.SK])==1
        click('Snap')
        draw('Circle',(100.45,50.4),(105,50.4))
        p=s.getPoint(6,3)
        assert max(abs(k-round(k)) for k in (p.x,p.y))>.1
        click('Snap')
        click('Finish')
        assert not w.editing() and w.tab==0
        print('PASS default rectangle + circles, selection, exact centers, fractional mode and Finish')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
