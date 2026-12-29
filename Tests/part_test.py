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
        import living_hinge as H
        w.new()
        s=M.sketch(w.d)
        M.profile(s,'box',(120,80))
        w.changed(s)
        w.solid(False,40)
        w.ribbon(0)
        def point(pt):
            x,y=v.notes.project(pt)
            return C.QPoint(round(x),round(v.height()-1-y))
        for kind,pt,size in [('Draft',(120,40,20),6),('Shell',(50,40,40),3)]:
            w.buttons[kind].click()
            T.qWait(420)
            dlg=w.edgeEditor
            T.mouseClick(v,Q.LeftButton,Q.NoModifier,point(pt))
            assert len(dlg.selected)==1,dlg.selected
            dlg.amount.setValue(size)
            T.qWait(400)
            assert dlg.apply.isEnabled(),dlg.info.text()
            if kind=='Shell':shot('Shell-Preview')
            dlg.apply.click()
            assert not w.edgeEditor
            T.qWait(200)
            print('PASS mouse',kind,flush=True)
        w.dirty=False
        w.new()
        w.ribbon(7)
        w.buttons['New body'].click()
        s=M.sketch(w.d,body=w.activeBody())
        M.profile(s,'box',(100,70))
        w.changed(s)
        w.solid(False,20)
        w.ribbon(7)
        w.buttons['New body'].click()
        w.buttons['Circle'].click()
        assert v.mode=='Circle'
        a,b=point((60,30,0)),point((78,30,0))
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,b,30)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
        assert M.owner(w.item())==w.d.Body001
        w.solid(False,35)
        w.ribbon(7)
        assert len(v.scene)==2,len(v.scene)
        errors=[]
        def click():
            dlg=W.QApplication.activeModalWidget()
            try:
                assert dlg.apply.isEnabled(),dlg.info.text()
                dlg.apply.click()
                assert not dlg.isVisible()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        for op in ['Union','Intersect','Subtract']:
            C.QTimer.singleShot(330,click)
            w.buttons[op].click()
            assert not errors,errors
            assert w.item().Name==op and len(v.scene)==1,(w.item().Name,len(v.scene))
            print('PASS',op,flush=True)
            if op!='Subtract':
                w.history(False)
                assert len(v.scene)==2
        shot('Body-Subtract')
        w.dirty=False
        w.load(root/'Draft-Shell.FCStd',True)
        w.pick('Shell')
        v.view('iso')
        shot('Draft-Shell')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
