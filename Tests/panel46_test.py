"""Exercise panel orientation through the Qt controls with a disposable drawing."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6 import QtCore as C, QtWidgets as W, QtTest
import FreeCAD as A
import json,traceback
T=QtTest.QTest

def run(w):
    with TemporaryDirectory() as temp:
        svg=Path(temp)/'panel.svg'
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="60mm" height="40mm" viewBox="0 0 60 40"><path d="M 2 2 H 58 V 38 H 2 Z"/><path d="M 5 5 L 17 12"/></svg>')
        w.new()
        w.ribbon(6)
        errors=[]
        def fill():
            dlg=w.edgeEditor
            try:
                assert len(dlg.rows)==1
                for spin,n in zip(dlg.rows[0][3],(14,23,7,30,40,20)):
                    spin.setValue(n)
                dlg.preview()
                assert dlg.apply.isEnabled(),dlg.info.text()
                T.mouseClick(dlg.apply,C.Qt.LeftButton)
                if dlg.isVisible():raise AssertionError(dlg.info.text())
            except Exception:
                errors.append(traceback.format_exc())
                dlg.reject()
        with patch.object(W.QFileDialog,'getOpenFileName',return_value=(str(svg),'')):
            C.QTimer.singleShot(700,fill)
            w.buttons['Panels from drawing'].click()
        assert not errors,errors
        obj,=w.visible_objects(w.d)
        data=json.loads(obj.VectorProfile.VectorData)
        assert data['tilt']==[40,20]
        rot=A.Rotation(A.Vector(1,0,0),40).multiply(A.Rotation(A.Vector(0,1,0),20))
        assert (obj.Shape.Solids[0].CenterOfMass-A.Vector(14,23,7)-rot.multVec(A.Vector(0,0,1.5))).Length<1e-5
        assert not w.activity.jobs
        w.dirty=False
        print('PASS END')
