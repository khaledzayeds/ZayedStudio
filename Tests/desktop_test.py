import traceback
from pathlib import Path
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W,QtTest
import FreeCAD as A
Q=C.Qt
T=QtTest.QTest
root=Path(__file__).resolve().parent
def run(w):
    try:
        v=w.v
        def shot(n):
            W.QApplication.processEvents();v.draw();T.qWait(180)
            im=w.grab()
            p=G.QPainter(im)
            p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
            p.end()
            im.save(str(root/(n+'.png')))
        def drag(x1,y1,x2,y2,button=Q.LeftButton):
            a=C.QPoint(x1,y1);b=C.QPoint(x2,y2)
            T.mousePress(v,button,Q.NoModifier,a)
            T.mouseMove(v,b,20);T.mouseRelease(v,button,Q.NoModifier,b)
        assert not A.GuiUp and v.scene
        print('PASS loaded',w.windowTitle(),v.width(),v.height())
        cam=v.cam
        pos=cam.GetPosition()
        drag(220,210,310,290,Q.MiddleButton)
        assert cam.GetPosition()!=pos
        center=cam.GetFocalPoint();drag(310,290,350,240,Q.RightButton)
        assert cam.GetFocalPoint()!=center
        scale=cam.GetParallelScale()
        ev=G.QWheelEvent(C.QPointF(300,300),C.QPointF(300,300),C.QPoint(),C.QPoint(0,120),Q.NoButton,Q.NoModifier,Q.ScrollUpdate,False)
        W.QApplication.sendEvent(v,ev)
        assert cam.GetParallelScale()<scale
        print('PASS orbit pan zoom')
        w.pick('Sketch001');w.inputs[2].setValue(122);old=w.d.ZLoft.Shape.Volume
        w.resizeDim(w.item(),2,False)
        assert w.d.ZLoft.Shape.Volume!=old
        print('PASS linked Loft edit')
        w.dirty=False;w.new()
        x,y=v.width()//2,v.height()//2
        w.buttons['Rectangle'].click();drag(x-140,y+85,x+140,y-85)
        print('rectangle',w.current)
        w.solid(False,15)
        before=w.item().Shape.Volume
        w.ribbon(1);w.buttons['Circle'].click();drag(x,y,x+35,y)
        w.solid(True,20)
        assert 0<w.item().Shape.Volume<before
        print('PASS sketch extrude circle cut',before,w.item().Shape.Volume)
        w.language();shot('desktop-cut')
        path=root/'Interactive.FCStd'
        w.d.saveAs(str(path));w.dirty=False;w.new();w.load(path)
        assert 0<w.d.Pocket.Shape.Volume<before
        print('PASS reopen part')
        w.ribbon(4);w.buttons['New sheet'].click();w.bend(True)
        assert w.d.SheetBend.Flat
        w.bend(False);w.dirty=False;w.ribbon(4);w.buttons['New box'].click()
        assert len(v.scene)==6
        print('PASS sheet, box')
        w.tabs.parentWidget().setVisible(True)
        w.language();w.load(root.parent/'Loft.FCStd',True)
        w.pick('ZLoft');shot('desktop-loft')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
