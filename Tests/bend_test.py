from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import FreeCAD as A, traceback, math
from pathlib import Path
from depth_dialog import Depth
import face_ops as O
T=QtTest.QTest;Q=C.Qt
root=Path(__file__).parent
def run(w):
    v=w.v
    def shot(n):
        W.QApplication.processEvents();v.draw();T.qWait(180)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/(n+'.png')))
    try:
        import model as M, wood, wood_bend as B
        w.new()
        s=M.sketch(w.d)
        M.profile(s,'box',(200,120))
        p=wood.apply(s,'Oak',4,0,.2)
        h=M.sketch(w.d,face=M.topface(p))
        M.profile(h,'circle',(160,40,22))
        src=M.solid(h,True,8,False,True)
        w.changed(src)
        v.view('top')
        T.qWait(200)
        def xy(x,y):
            u,z=v.notes.project((x,y,4))
            return C.QPoint(round(u),round(v.height()-1-z))
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,xy(70,60))
        assert w.face,w.current
        w.ribbon(4)
        w.buttons['Wood Bend'].click()
        assert v.mode=='BendLine'
        errors=[]
        def editor():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                assert abs(dlg.center.value()-100)<.5
                assert v.solidPreview and dlg.apply.isEnabled(),dlg.info.text()
                before=v.bounds
                dlg.angle.setValue(65)
                T.qWait(230)
                assert before!=v.bounds and dlg.apply.isEnabled()
                before=v.bounds
                dlg.radius.setValue(16)
                T.qWait(230)
                assert before!=v.bounds and dlg.apply.isEnabled()
                dlg.center.setValue(160)
                T.qWait(230)
                assert not dlg.apply.isEnabled() and not v.solidPreview
                dlg.center.setValue(100)
                T.qWait(250)
                assert dlg.apply.isEnabled()
                dlg.apply.click()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(250,editor)
        a,b=xy(100,15),xy(100,105)
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,b,25)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
        assert not errors,errors
        o=B.feature(w.d)
        assert B.values(o)==(True,100,65,16,False)
        print('PASS mouse face, center line drag, live angle and radius, invalid hole, apply')
        w.buttons['Unfold'].click()
        assert o.Flat and abs(o.Shape.BoundBox.ZLength-4)<1e-5
        w.buttons['Fold'].click()
        assert not o.Flat
        w.pick(p.Name)
        T.mouseClick(w.tree.viewport(),Q.LeftButton,Q.NoModifier,w.tree.visualItemRect(w.nodes[o.Name]).center())
        assert w.item()==o
        def change():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            dlg.angle.setValue(90)
            dlg.radius.setValue(20)
            T.qWait(250)
            dlg.apply.click() if dlg.apply.isEnabled() else dlg.reject()
        C.QTimer.singleShot(200,change)
        w.buttons['Wood Bend'].click()
        assert B.values(o)==(True,100,90,20,False)
        print('PASS fold, unfold and tree edit')
        w.dirty=False
        w.load(root/'Wood-Bend.FCStd',True)
        w.ribbon(4)
        w.pick('WoodBend')
        v.view('iso')
        shot('Wood-Bend')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
