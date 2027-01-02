"""Assembly More actions and display-only isolation."""
from PySide6 import QtCore as C,QtTest
from pathlib import Path
import traceback
import FreeCAD as A, Part, context_parts as CP
import assembly_ops as O
T=QtTest.QTest
Q=C.Qt
def run(w):
    w.new()
    a,b=CP.insert(w.d,[('Floor',Part.makeBox(30,20,5)),('Wall',Part.makeBox(5,20,15,A.Vector(55,0,0)))],A.Vector())
    w.changed(a)
    w.ribbon(6)
    w.v.view('iso')
    def trigger(label,callback=None):
        errors=[]
        def go():
            panel=w.edgeEditor
            try:callback(panel)
            except Exception:
                errors.append(traceback.format_exc())
                panel.reject()
        if callback:C.QTimer.singleShot(400,go)
        next(a for m in w.moreMenus for a in m.actions() if a.text()==label).trigger()
        assert not errors,errors
    trigger('Isolate')
    assert all(bool(actor.GetVisibility())==(name==a.Name) for actor,name in w.v.items.items())
    assert len(w.visible_objects(w.d))==2
    trigger('Show all')
    assert all(actor.GetVisibility() for actor in w.v.items)
    def path(p):
        p.axis.setCurrentIndex(0)
        T.qWait(400)
        p.apply.click()
        assert 'Blocked' in p.info.text(),p.info.text()
        p.reject()
    trigger('Insertion check',path)
    def copy(p):
        p.axis.setCurrentIndex(1)
        p.step.setValue(32)
        p.count.setValue(3)
        T.qWait(300)
        assert p.apply.isEnabled(),p.info.text()
        p.apply.click()
    trigger('Linear components',copy)
    assert len(w.visible_objects(w.d))==4
    assert O.ours(w.item())
    trigger('Edit source')
    assert w.item()==a
    w.ribbon(6)
    def group(p):
        p.checks[b.Name].click()
        T.qWait(400)
        assert p.apply.isEnabled(),p.info.text()
        p.apply.click()
    trigger('Rigid subassembly',group)
    assert w.item().FollowBase==a
    trigger('Assembly status')
    status=w.edgeEditor
    assert status.rows.count()>=4
    status.reject()
    trigger('Assembly sequence')
    p=w.edgeEditor
    p.reorder(1)
    rows=list(p.order)
    p.saveOrder()
    p.reject()
    path=Path(__file__).with_name('Order57.FCStd')
    w.d.saveAs(str(path))
    w.dirty=False
    w.new()
    w.load(path,True)
    w.ribbon(6)
    trigger('Assembly sequence')
    assert w.edgeEditor.order==rows and w.edgeEditor.manual
    w.edgeEditor.reject()
    w.dirty=False
    print('PASS END')
