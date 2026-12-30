"""Run after vector_test with the external butterfly fixture in a disposable copy."""
import math,traceback,time
from pathlib import Path
from PySide6 import QtWidgets as W,QtCore as C,QtTest,QtGui as G
import vector_display as D,vector_sketch as V
T=QtTest.QTest
root=Path(__file__).parent

def run(w):
    try:
        for name in ('VectorExtrude','VectorCut'):
            w.dirty=False
            w.load(root/(name+'26.FCStd'),True)
            o=w.d.getObject(name)
            w.pick(o.Name)
            volumes=[solid.Volume for solid in o.Shape.Solids]
            assert len(volumes)>1
            errors=[]
            def select():
                dlg=w.edgeEditor
                try:
                    box=next(b for b in dlg.findChildren(W.QCheckBox) if b.text()=='Keep largest solid only')
                    assert box.isVisible() and not box.isChecked()
                    T.mouseClick(box,C.Qt.LeftButton,pos=C.QPoint(9,box.height()//2))
                    assert box.isChecked()
                    assert dlg.overlays and dlg.apply.isEnabled(),dlg.info.text()
                    T.mouseClick(dlg.apply,C.Qt.LeftButton)
                except Exception:
                    errors.append(traceback.format_exc())
                    if dlg:dlg.reject()
            C.QTimer.singleShot(200,select)
            button=next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()=='Edit operation')
            T.mouseClick(button,C.Qt.LeftButton)
            assert not errors,errors
            assert o.KeepLargest and len(o.Shape.Solids)==1
            assert math.isclose(o.Shape.Volume,max(volumes),rel_tol=1e-7)
            assert len(V.outline(o.VectorProfile.VectorData).geoms)>1
            print('PASS largest',name,o.Shape.Volume,flush=True)
            w.v.view('iso');T.qWait(250)
            shot=w.grab()
            painter=G.QPainter(shot)
            painter.drawPixmap(w.v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(w.v.winId())))
            painter.end()
            assert shot.save(str(root/(name+'27.png')))
            w.d.saveAs(str(root/(name+'27.FCStd')))
            start=time.perf_counter()
            pts,cells=D.mesh(*o.Proxy.prism)
            elapsed=time.perf_counter()-start
            start=time.perf_counter()
            o.Shape.tessellate(.12)
            print('Mesh seconds',name,'planar',elapsed,'CAD',time.perf_counter()-start,flush=True)
            w.dirty=False
            w.new()
            w.load(root/(name+'27.FCStd'),True)
            o=w.d.getObject(name)
            assert o.KeepLargest and len(o.Shape.Solids)==1
            assert math.isclose(o.Shape.Volume,max(volumes),rel_tol=1e-7)
            print('PASS reopen',name,flush=True)
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
