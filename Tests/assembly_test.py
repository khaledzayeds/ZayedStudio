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
        import assembly as J
        w.ribbon(6)
        w.buttons['New assembly'].click()
        assert J.root(w.d)
        errors=[]
        def add(axis,pos,label):
            def enter():
                dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
                try:
                    dlg.axis.setCurrentIndex(axis)
                    dlg.position.setValue(pos)
                    if label=='Shelf':
                        dlg.mm.setValue(127)
                        assert abs(dlg.position.value()-50)<.0001
                        dlg.position.setValue(pos)
                        assert abs(dlg.mm.value()-139.7)<.0001
                    dlg.name.setText(label)
                    T.mouseClick(dlg.apply,Q.LeftButton)
                    assert not dlg.isVisible()
                except Exception:
                    errors.append(traceback.format_exc())
                    if dlg:dlg.reject()
            C.QTimer.singleShot(250,enter)
            w.buttons['Add panel'].click()
            assert not errors,errors
        add(2,0,'Base')
        add(0,0,'Left')
        add(0,100,'Right')
        add(2,55,'Shelf')
        a,b,c,s=J.parts(w.d)
        assert w.item()==s
        k=J.key(b.Name,s.Name)
        w.joints[k].setCurrentIndex(1)
        w.applyJoints.click()
        assert J.config(J.root(w.d))['joints'][k]=='Tabs'
        print('PASS UI create four panels and switch to tabs',flush=True)
        w.buttons['Dimensions'].click()
        w.inputs['Width'].setValue(450)
        w.inputs['Thickness'].setValue(8)
        w.applySizes.click()
        assert abs(s.Shape.BoundBox.ZMin-(260-8)*.55)<.001
        assert abs(c.Shape.BoundBox.XMin-442)<.001
        w.buttons['Explode'].click()
        assert any(any(a.GetPosition()) for a in v.items)
        shot('Assembly-Exploded')
        w.buttons['Assemble'].click()
        assert all(not any(a.GetPosition()) for a in v.items)
        w.pick(s.Name)
        path=root/'Panel-Shelf.FCStd'
        w.d.saveAs(str(path))
        w.dirty=False
        w.new()
        w.load(path,True)
        assert len(J.parts(w.d))==4
        assert J.config(J.root(w.d))['joints'][k]=='Tabs'
        w.pick(J.parts(w.d)[-1].Name)
        v.view('iso')
        shot('Panel-Shelf')
        w.load(root/'Panel-Assembly.FCStd',True)
        w.pick(J.parts(w.d)[-1].Name)
        v.view('iso')
        shot('Panel-Assembly')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
