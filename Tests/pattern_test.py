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
        import body_pattern as P,pattern_ui as UI
        w.new()
        s=M.sketch(w.d)
        M.profile(s,'box',(30,16))
        w.changed(s)
        w.solid(False,8)
        w.ribbon(7)
        def operate(mode,btn,cancel=False):
            errors=[]
            def click():
                dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
                try:
                    assert isinstance(dlg,UI.Editor)
                    assert dlg.screen().availableGeometry().contains(dlg.geometry()),dlg.geometry()
                    assert dlg.apply.isEnabled(),dlg.info.text()
                    assert v.solidPreview
                    f=dlg.fields
                    if mode=='Move':f['Degrees'].setValue(90)
                    if mode=='Linear':
                        f['Delta'][0].setValue(2)
                        T.qWait(300)
                        assert not dlg.apply.isEnabled() and not v.solidPreview
                        f['Delta'][0].setValue(80)
                        f['Rows'].setValue(2)
                    if mode=='Circular':f['Count'].setValue(6)
                    T.qWait(400)
                    assert dlg.apply.isEnabled(),dlg.info.text()
                    if cancel:dlg.reject()
                    else:dlg.apply.click()
                    assert not dlg.isVisible()
                except Exception:
                    errors.append(traceback.format_exc())
                    if dlg:dlg.reject()
            C.QTimer.singleShot(330,click)
            btn.click()
            assert not errors,errors
            assert not v.solidPreview
        for mode,n in [('Move',1),('Mirror',2),('Linear',12)]:
            btn=w.buttons[UI.LABELS[mode].split('/')[0]]
            operate(mode,btn)
            assert P.ours(w.item()) and len(w.item().Shape.Solids)==n and len(v.scene)==1
            print('PASS',mode,n,flush=True)
        v.view('iso')
        shot('Grid-Preview')
        w.dirty=False
        w.load(root/'Bolt-Circle.FCStd',True)
        w.ribbon(7)
        w.pick('CircularBody')
        btn=next(w.fields.itemAt(i).widget() for i in range(w.fields.count()) if isinstance(w.fields.itemAt(i).widget(),W.QPushButton))
        operate('Circular',btn,True)
        assert w.d.CircularBody.Count==12
        operate('Circular',btn)
        assert w.d.CircularBody.Count==6
        assert abs(w.d.Subtract.Shape.Volume-176582.639873)<.001
        w.history(False)
        assert w.d.CircularBody.Count==12 and abs(w.d.Subtract.Shape.Volume-168439.631715)<.001
        assert len(v.scene)==1
        w.pick('CircularBody')
        v.view('iso')
        w.dirty=False
        w.caption()
        shot('Bolt-Circle')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
