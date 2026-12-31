"""Desktop: pick, ground, drag, rotate, cancel, mate and reopen two panels."""
from pathlib import Path
import traceback
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import vector_panels as P,component_motion as M,face_mate as F,flat_parts
T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent

def run(w):
    w.dirty=False
    w.new()
    data=dict(filename='fixture.svg',width=100,height=80,x=0,y=0,angle=0,selected=[0],
              paths=[dict(op='Cut',points=[(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5),(-.5,-.5)])])
    rib=dict(data,width=50,height=35,scores=[dict(op='Engrave',points=[(-.4,y),(0,y+.18),(.4,y)]) for y in (-.3,0,.27)])
    a,b=P.make(w.d,[(data,'Floor','XY',(0,0,0),0),(rib,'Panel','XY',(95,0,0),0)],3,True)
    w.changed(a)
    w.ribbon(6)
    w.v.view('top')
    def click(button):
        W.QApplication.processEvents()
        assert button.isEnabled() and button.isVisible(),button.text()
        T.mouseClick(button,Q.LeftButton)
    def modal(name,fn):
        errors=[]
        def act():
            dlg=w.edgeEditor
            try:
                fn(dlg)
                assert not dlg.isVisible()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(400,act)
        click(w.buttons[name])
        assert not errors,errors
    def pt(x,y):return C.QPoint(round(x),round(w.v.height()-1-y))
    def pick(o):
        T.mouseClick(w.v,Q.LeftButton,Q.NoModifier,pt(*w.v.notes.project(o.Shape.BoundBox.Center)))
        T.qWait(200)
    def lock(d):
        pick(a)
        assert d.obj==a and d.pin.isChecked()
        click(d.apply)
    modal('Fix or float',lock)
    assert M.fixed(a)
    def move(d):
        d.frameView('top')
        pick(b)
        assert d.obj==b and d.arrowHits,d.info.text()
        x,y,*_=d.arrowHits[0]
        T.mousePress(w.v,Q.LeftButton,Q.NoModifier,pt(x,y))
        T.mouseMove(w.v,pt(x+28,y),60)
        T.mouseRelease(w.v,Q.LeftButton,Q.NoModifier,pt(x+28,y))
        assert d.fields[0].value()>0
        d.fields[2].setValue(18)
        d.fields[3].setValue(45)
        d.fields[5].setValue(20)
        T.qWait(250)
        assert d.apply.isEnabled(),d.info.text()
        d.frameView('iso')
        T.qWait(300)
        im=w.grab()
        painter=G.QPainter(im)
        painter.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
        painter.end()
        assert im.save(str(root/'Move43.png'))
        click(d.apply)
    modal('Move component',move)
    obj=w.item()
    assert M.ours(obj) and len(w.v.scene)==2 and obj.RotationXYZ.x==45
    def cancel(d):
        d.fields[2].setValue(8)
        T.qWait(180)
        click(d.cancel)
    modal('Move component',cancel)
    assert obj.Translation.z==18
    w.pick(a.Name)
    def mount(d):
        for box,o in zip(d.parts,(a,obj)):box.setCurrentIndex(box.findData(o.Name))
        for box,o,z in zip(d.faces,(a,obj),(1,-1)):
            direction=o.Shape.Placement.Rotation.multVec(M.V(0,0,z))
            key=next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if f.normalAt(0,0).dot(direction)>.99)
            box.setCurrentIndex(box.findData(key))
        T.qWait(220)
        assert d.apply.isEnabled(),d.info.text()
        click(d.apply)
    modal('Mate faces',mount)
    assert F.ours(w.item())
    path=root/'Move43.FCStd'
    aName=a.Name
    w.d.saveAs(str(path))
    w.dirty=False
    w.new()
    w.load(path,True)
    assert len(w.v.scene)==2 and M.fixed(w.d.getObject(aName))
    job=flat_parts.extract(w.visible_objects(w.d),3)
    assert sum(len(p[1].marks) for p in job)==3
    print('PASS END',flush=True)
