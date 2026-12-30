"""Exercise the new commands via Qt on a ribbed base and an unrelated assembly."""
from pathlib import Path
from unittest.mock import patch
import traceback
from PySide6 import QtCore as C,QtWidgets as W,QtTest
import linked_engine as fixture
import model as M

T=QtTest.QTest
root=Path(__file__).parent


def run(w):
    def modal(name,action):
        errors=[]
        def fill():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                action(dlg)
                assert not dlg.isVisible()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(350,fill)
        T.mouseClick(w.buttons[name],C.Qt.LeftButton)
        assert not errors,errors
        print('PASS',name,flush=True)
    def link(dlg):
        target,source=dlg.findChildren(W.QComboBox)
        for box,key in [(target,'Pad001 · Length'),(source,'Pad · Length')]:
            box.setCurrentIndex(next(i for i in range(box.count()) if key in box.itemText(i)))
        next(b for b in dlg.findChildren(W.QPushButton) if b.text()=='Apply').click()
    def copy(dlg):
        dlg.combo.setCurrentIndex(dlg.combo.findData('Body001'))
        dlg.fields['Delta'][0].setValue(50)
        T.qWait(350)
        assert dlg.apply.isEnabled(),dlg.info.text()
        dlg.apply.click()
    def cut(dlg):
        for box,key in zip(dlg.boxes,targets):
            box.setCurrentIndex(box.findData(key))
        assert dlg.apply.isEnabled(),dlg.info.text()
        dlg.apply.click()
    def export(dlg):
        dlg.values[2].setValue(t)
        dlg.build.click()
        assert len(dlg.placed)==count,dlg.info.text()
        assert sum(len(p[1]) for p in dlg.placed)==contours,dlg.info.text()
        T.qWait(250)
        assert dlg.grab().save(str(root/(name+'.png')))
        for btn,ext in zip(dlg.outputs,['.dxf','.svg']):
            path=root/(name+ext)
            with patch.object(w,'output',return_value=str(path)):btn.click()
            assert path.read_text().count('LWPOLYLINE' if ext=='.dxf' else '<polygon')==contours
        dlg.reject()
    try:
        w.new()
        base,rib=fixture.fixture(w.d)
        w.changed(rib)
        w.ribbon(7)
        modal('Link dimensions',link)
        w.ribbon(7)
        modal('Linked copy',copy)
        for targets in [('Body','Body001'),('Slot','InstanceBody')]:
            w.ribbon(7)
            modal('Fit slot',cut)
        M.resize(base,-1,4)
        assert rib.Length.Value==4
        w.changed(w.d.Slot001)
        assert len(w.v.scene)==3,len(w.v.scene)
        path=root/'Ribs33.FCStd'
        w.d.saveAs(str(path))
        w.dirty=False
        w.new()
        w.load(path,True)
        w.ribbon(5)
        name,t,count,contours='Ribs33',4,3,5
        modal('Prepare for laser',export)
        w.dirty=False
        w.load(root/'Hilal.FCStd',True)
        w.ribbon(5)
        name,t,count,contours='Flat33',3,11,199
        modal('Prepare for laser',export)
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
