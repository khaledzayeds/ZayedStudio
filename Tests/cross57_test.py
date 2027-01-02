"""Cross lap clearance, preview, contact suggestion and batch undo."""
from PySide6 import QtCore as C, QtTest
import FreeCAD as A, Part, context_parts as CP,flat_parts,traceback
from pathlib import Path
T=QtTest.QTest
V=A.Vector
def run(w):
    w.new()
    a,b=CP.insert(w.d,[('A',Part.makeBox(100,3,40)),('B',Part.makeBox(3,60,40,V(40,-25,0)))],V())
    w.changed(a)
    w.ribbon(6)
    w.v.view('iso')
    errors=[]
    def check():
        p=w.edgeEditor
        try:
            p.gap.setValue(.2)
            p.reverse.click()
            T.qWait(400)
            assert p.apply.isEnabled(),p.info.text()
            p.apply.click()
        except Exception:
            errors.append(traceback.format_exc())
            p.reject()
    C.QTimer.singleShot(400,check)
    next(a for m in w.moreMenus for a in m.actions() if a.text()=='Cross lap').trigger()
    assert not errors,errors
    visible=w.visible_objects(w.d)
    assert len(visible)==len(flat_parts.extract(visible,3,0))==2
    assert abs(w.d.LapResult.Shape.Volume-11808)<1e-6
    w.d.saveAs(str(Path(__file__).with_name('Cross57.FCStd')))
    w.dirty=False
    w.new()
    a,b=CP.insert(w.d,[('Floor',Part.makeBox(100,60,3)),('Wall',Part.makeBox(80,3,35,V(10,20,3)))],V())
    w.changed(a)
    w.ribbon(6)
    w.v.view('iso')
    w.rowTools[6,'Smart Joinery'].click()
    p=w.edgeEditor
    T.qWait(400)
    p.findContacts()
    T.qWait(600)
    assert p.apply.isEnabled(),p.info.text()
    p.apply.click()
    assert w.d.SmartJoint.Count==3
    w.history(False)
    assert not w.d.getObject('SmartJoint')
    c=CP.insert(w.d,[('Wall2',Part.makeBox(80,3,35,V(10,40,3)))],V())[0]
    w.changed(a)
    w.ribbon(6)
    def batch():
        p=w.edgeEditor
        try:
            assert len(p.pairs)==2 and p.apply.isEnabled(),p.info.text()
            p.apply.click()
        except Exception:
            errors.append(traceback.format_exc())
            p.reject()
    C.QTimer.singleShot(450,batch)
    next(a for m in w.moreMenus for a in m.actions() if a.text()=='Batch joints').trigger()
    assert not errors,errors
    assert len(w.visible_objects(w.d))==3 and w.d.getObject('SmartJoint001')
    w.d.saveAs(str(Path(__file__).with_name('Batch57.FCStd')))
    w.history(False)
    assert not w.d.getObject('SmartJoint')
    w.dirty=False
    print('PASS END')
