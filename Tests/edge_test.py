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
        M.profile(s,'box',(120,75))
        w.changed(s)
        w.solid(False,24)
        w.ribbon(0)
        errors=[]
        def enter(kind,edit=False):
            dlg=w.edgeEditor
            if dlg and not dlg.ready:
                C.QTimer.singleShot(250,lambda:enter(kind,edit))
                return
            try:
                assert dlg.kind==kind
                v1=dlg.input
                if not edit:
                    pt=(120,75,12) if kind=='Fillet' else (60,0,24)
                    x,y=v1.notes.project(pt)
                    T.mouseClick(v1,Q.LeftButton,Q.NoModifier,C.QPoint(round(x),round(v1.height()-1-y)))
                    assert len(dlg.selected)==1,dlg.selected
                    if kind=='Fillet':
                        for i,e in enumerate(dlg.edges):
                            if e.BoundBox.XMax<.01 and e.BoundBox.YMin>74 and e.BoundBox.ZLength>23:
                                dlg.options.item(i).setCheckState(Q.Checked)
                        assert len(dlg.selected)==2
                dlg.amount.setValue(500)
                T.qWait(250)
                assert not dlg.apply.isEnabled()
                dlg.amount.setValue(10 if edit else 12 if kind=='Fillet' else 4)
                T.qWait(350)
                assert dlg.apply.isEnabled(),dlg.info.text()
                if not edit and kind=='Fillet':
                    shot('Fillet-Preview')
                dlg.apply.click()
                assert not dlg.isVisible(),dlg.info.text()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        for kind in ('Fillet','Chamfer'):
            w.buttons[kind].click()
            T.qWait(360)
            enter(kind)
            T.qWait(150)
            assert not errors,errors
            assert w.item().TypeId=='PartDesign::'+kind
            print('PASS mouse',kind,flush=True)
        w.pick('Fillet')
        btn=next(w.fields.itemAt(i).widget() for i in range(w.fields.count()) if isinstance(w.fields.itemAt(i).widget(),W.QPushButton))
        btn.click()
        T.qWait(360)
        enter('Fillet',True)
        assert not errors,errors
        assert w.d.Fillet.Radius.Value==10
        w.dirty=False
        w.load(root/'Edge-Part.FCStd',True)
        w.pick('Fillet')
        v.view('iso')
        shot('Edge-Part')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
