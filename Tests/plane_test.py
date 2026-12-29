"""Exercise plane selection, reopening and manual constraint tools with Qt events."""
import traceback
from PySide6 import QtCore as C,QtWidgets as W,QtTest
import FreeCAD as A
T=QtTest.QTest
Q=C.Qt

def run(w):
    try:
        v=w.v
        def click(widget,p=None):
            T.mouseClick(widget,Q.LeftButton,Q.NoModifier,p or widget.rect().center())
        def point(p):
            x,y=v.notes.project(tuple(p))
            return C.QPoint(round(x),round(v.height()-1-y))
        def plane(index):
            w.dirty=False
            w.new()
            w.raise_();w.activateWindow()
            T.qWait(250)
            click(w.planes,C.QPoint(8 if w.ar else w.planes.width()-8,w.planes.height()//2))
            T.qWait(180)
            lst=w.planes.view()
            p=lst.visualRect(lst.model().index(index,0)).intersected(lst.viewport().rect()).center()
            T.mouseMove(lst.viewport(),p,50)
            T.qWait(450)
            click(lst.viewport(),p)
            T.qWait(150)
        for index,normal in [(2,(0,-1,0)),(3,(1,0,0))]:
            plane(index)
            click(w.buttons['Line'])
            mid=v.rect().center()
            click(v,mid)
            click(v,mid+C.QPoint(95,-38))
            click(w.buttons['Finish'])
            T.qWait(160)
            s=w.item()
            assert (s.Placement.Rotation.multVec(A.Vector(0,0,1))-A.Vector(*normal)).Length<1e-6
            assert s.GeometryCount==1
            kind='Horizontal' if index==2 else 'Vertical'
            def pick():
                menu=W.QApplication.activePopupWidget()
                if menu:click(menu,menu.actionGeometry(menu.actions()[index-2]).center())
            C.QTimer.singleShot(300,pick)
            click(w.buttons['Relations'])
            assert w.pencil.active and w.pencil.tool==kind
            g=s.Geometry[0]
            click(v,point(s.Placement.multVec((g.StartPoint+g.EndPoint)*.5)))
            assert s.Constraints[-1].Type==kind
            T.qWait(150)
            click(w.buttons['Circle'])
            T.mousePress(v,Q.LeftButton,Q.NoModifier,mid)
            T.mouseMove(v,mid+C.QPoint(32,0),30)
            T.mouseRelease(v,Q.LeftButton,Q.NoModifier,mid+C.QPoint(32,0))
            assert s.GeometryCount==2
            print('PASS plane, manual relation and append',index,kind)
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
