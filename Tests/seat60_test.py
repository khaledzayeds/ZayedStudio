"""Start with Placed59.FCStd produced by house59_test in the same disposable Tests folder."""
from pathlib import Path
import traceback
from PySide6 import QtCore as C, QtWidgets as W, QtTest, QtGui as G



T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent

def run(w):
    v=w.v
    w.dirty=False
    w.load(root/'Placed59.FCStd',True)
    w.ribbon(0)
    import component_motion as CM,FreeCAD as A,face_ops,math
    def click(b):
        T.qWait(130)
        assert b.isVisible() and b.isEnabled(),b.text()
        T.mouseClick(b,Q.LeftButton)
        T.qWait(180)
    def execute(b,fn):
        errors=[]
        def go():
            panel=getattr(w,"edgeEditor",None) or W.QApplication.activeModalWidget()
            try:fn(panel)
            except Exception:
                errors.append(traceback.format_exc())
                if panel:panel.reject()
        C.QTimer.singleShot(500,go)
        click(b)
        assert not errors,errors
    def point(x,y,z=0):
        v.r.SetWorldPoint(x,y,z,1)
        v.r.WorldToDisplay()
        a,b,_=v.r.GetDisplayPoint()
        scale=v.devicePixelRatioF()
        pos=C.QPoint(round(a/scale),round((v.GetRenderWindow().GetSize()[1]-1-b)/scale))
        assert v.rect().contains(pos),pos
        return pos
    def depth(panel):
        panel.length.setValue(3)
        T.qWait(400)
        click(panel.apply)
    parts=[o for o in w.d.Objects if CM.ours(o)]
    w.ribbon(6)
    obj=parts[6]
    w.pick(obj.Name)
    def seat(p):
        p.seat.click()
        assert p.linkSeat.isChecked()
        for g,y in zip(parts[:2],(1.5,68.5)):p.pick(g.Name,(75,y,68))
        assert p.apply.isEnabled(),p.info.text()
        p.apply.click()
    execute(w.buttons['Move component'],seat)
    assert CM.seated(obj)
    print('PASS link')
    w.ribbon(0)
    v.view('iso')
    T.qWait(300)
    f=max((face for face in obj.Shape.Faces if face.normalAt(0,0).z>.8),key=lambda face:face.Area)
    T.mouseClick(v,Q.LeftButton,pos=point(*f.CenterOfMass))
    T.qWait(300)
    assert w.face and w.face[0]==obj.Name,w.face
    print('face',w.face)
    w.bodyName=''
    click(w.rowTools[1,'Circle'])
    assert v.frame
    a=point(*v.frame.Base)
    T.mouseClick(v,Q.LeftButton,pos=a)
    T.mouseMove(v,a+C.QPoint(25,0),40)
    T.keyClicks(v,'10')
    T.keyClick(v,Q.Key_Return)
    T.qWait(250)
    assert w.editing()
    click(w.rowTools[1,'Finish'])
    def cut(p):
        p.length.setValue(5)
        T.qWait(500)
        assert p.apply.isEnabled(),p.info.text()
        p.apply.click()
    execute(w.rowTools[0,'Cut'],cut)
    o=w.item()
    assert face_ops.linked(o)
    assert abs(obj.Shape.Volume-o.Shape.Volume-math.pi*75)<1e-5
    path=root/'SlopeCut60.FCStd'
    w.d.saveAs(str(path))
    w.dirty=False
    w.new()
    w.load(path,True)
    assert abs(w.d.FaceCut.Target.Shape.Volume-w.d.FaceCut.Shape.Volume-math.pi*75)<1e-5
    print('PASS END')
