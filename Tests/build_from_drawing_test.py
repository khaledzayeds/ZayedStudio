"""Operator inputs for one reference. The application receives only the vector file."""
from pathlib import Path
import traceback
from unittest.mock import patch
from PySide6 import QtCore as C, QtWidgets as W, QtGui as G, QtTest
import vector_sketch as V
import json

T=QtTest.QTest
root=Path(__file__).parent
poses=[
 ('Arch','XZ',(0,1.5,105),0),
 ('Plinth','XY',(0,0,0),-90),
 ('Front','XZ',(0,-20,108),0),
 ('Left','YZ',(-23,0,108),0),
 ('Roof','XY',(0,0,144),0),
 ('Back','XZ',(0,23,108),0),
 ('Right','YZ',(20,0,108),0),
 ('Floor','XY',(0,0,69),0),
 ('Eye','YZ',(-1.5,0,153),0),
 ('Brace A','YZ',(-61.5,0,12.5),0),
 ('Brace B','YZ',(58.5,0,12.5),0)]


def run(w):
    try:
        w.new()
        w.ribbon(6)
        errors=[]
        def fill():
            dlg=w.edgeEditor
            try:
                assert len(dlg.rows)==11
                for i,((_,label,plane,fields),(name,orient,coords,angle)) in enumerate(zip(dlg.rows,poses)):
                    dlg.parts.setCurrentIndex(i)
                    label.setText(name)
                    plane.setCurrentText(orient)
                    for f,value in zip(fields,(*coords,angle)):
                        f.setValue(value)
                dlg.fitAll()
                assert dlg.ok.isEnabled() and len(dlg.meshes)==11,dlg.info.text()
                dlg.wood.setChecked(True)
                dlg.parts.setCurrentIndex(2)
                w.v.view('iso')
                dlg.fitAll()
                T.qWait(250)
                im=w.grab()
                p=G.QPainter(im)
                p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
                p.end()
                assert im.save(str(root/'Panels38.png'))
                assert dlg.grab().save(str(root/'Place35.png'))
                T.mouseClick(dlg.ok,C.Qt.LeftButton)
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(400,fill)
        with patch.object(W.QFileDialog,'getOpenFileName',return_value=(str(root/'Hilal.dxf'),'')):
            T.mouseClick(w.buttons['Panels from drawing'],C.Qt.LeftButton)
        assert not errors,errors
        assert len(w.v.scene)==11,len(w.v.scene)
        assert sum(V.sketch(o) for o in w.d.Objects)==11
        assert sum(V.feature(o) for o in w.d.Objects)==11
        print('PASS 11 profiles + 11 extrusions',flush=True)
        path=root/'FromDrawing35.FCStd'
        w.d.saveAs(str(path))
        w.dirty=False
        w.new()
        w.load(path,True)
        assert len(w.v.scene)==11
        v=w.v
        if v.gridOn:v.gridToggle()
        v.cam.SetFocalPoint(0,0,101)
        v.cam.SetPosition(235,-500,220)
        v.cam.SetViewUp(0,0,1)
        v.cam.SetParallelScale(121)
        v.draw()
        T.qWait(400)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/'FromDrawing35.png'))
        source={o.Label.split(' · ')[0]:o.Shape for o in w.d.Objects if V.feature(o)}
        assert abs(source['Arch'].BoundBox.ZMax-210)<1e-4
        assert abs(source['Plinth'].BoundBox.XLength-164)<1e-4
        assert abs(source['Front'].BoundBox.YMin+23)<1e-4
        assert abs(source['Left'].BoundBox.XMin+23)<1e-4
        assert sum(len(json.loads(o.VectorData)['paths']) for o in w.d.Objects if V.sketch(o))==199
        print('PASS reopen',flush=True)
        w.ribbon(5)
        def arrange():
            dlg=W.QApplication.activeModalWidget()
            try:
                dlg.build.click()
                assert len(dlg.placed)==11,dlg.info.text()
                assert sum(len(item[1]) for item in dlg.placed)==199
                with patch.object(w,'output',return_value=str(root/'Recut35.dxf')):
                    dlg.outputs[0].click()
                assert (root/'Recut35.dxf').read_text().count('LWPOLYLINE')==199
            except Exception:
                errors.append(traceback.format_exc())
            finally:
                if dlg:dlg.reject()
        C.QTimer.singleShot(350,arrange)
        T.mouseClick(w.buttons['Prepare for laser'],C.Qt.LeftButton)
        assert not errors,errors
        print('PASS export',flush=True)
        from itertools import combinations
        for (a,s),(b,t) in combinations(source.items(),2):
            if s.BoundBox.intersect(t.BoundBox):
                overlap=s.common(t).Volume
                assert overlap<1e-4,(a,b,overlap)
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
