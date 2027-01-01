"""Link two bodies and move the parent by selecting the child."""
from pathlib import Path
from PySide6 import QtCore as C, QtWidgets as W, QtGui as G, QtTest
import FreeCAD as A, model as M, body_ops, component_motion as CM
T=QtTest.QTest

def run(w):
    w.dirty=False
    w.new()
    def box(x,y,z,width,height,t,body=None):
        s=M.sketch(w.d,body=body or body_ops.new(w.d))
        s.Placement=A.Placement(A.Vector(x,y,z),A.Rotation())
        M.profile(s,'box',(width,height))
        return M.solid(s,body is not None,t)
    base=box(0,0,0,36,30,3)
    plate=box(10.9,8.4,3,6.2,3.2,4,base.getParentGeoFeatureGroup())
    tab=box(45,20,0,6,3,18)
    w.changed(tab)
    v=w.v
    w.ribbon(6)
    v.view('top')
    v.view('fit')
    def click(btn):
        T.mouseClick(btn,C.Qt.LeftButton)
        T.qWait(350)
    def pick(x,y,z):
        v.r.SetWorldPoint(x,y,z,1)
        v.r.WorldToDisplay()
        a,b,_=v.r.GetDisplayPoint()
        scale=v.devicePixelRatioF()
        pos=C.QPoint(round(a/scale),round((v.GetRenderWindow().GetSize()[1]-1-b)/scale))
        T.mouseClick(v,C.Qt.LeftButton,pos=pos)
        T.qWait(320)
        print(pos,w.edgeEditor.refs,w.edgeEditor.info.text(),flush=True)
    def interact(button,fn):
        errors=[]
        def fill():
            try:fn()
            except Exception:
                import traceback
                errors.append(traceback.format_exc())
                if w.edgeEditor:w.edgeEditor.reject()
        C.QTimer.singleShot(450,fill)
        click(button)
        assert not errors,errors
    def create():
        ed=w.edgeEditor
        pick(19,10,3)
        pick(48,21.5,18)
        assert ed.refs==[plate,tab] and ed.ok.isEnabled(),ed.info.text()
        click(ed.ok)
    interact(w.buttons['Rigid link'],create)
    child=w.item()
    assert child.FollowBase==plate
    def move():
        ed=w.edgeEditor
        assert ed.obj==plate
        ed.fields[0].setValue(10)
        ed.fields[5].setValue(90)
        T.qWait(420)
        assert ed.ok.isEnabled(),ed.info.text()
        assert {v.items[a] for a,_ in ed.changedActors}=={child.Name,plate.Name}
        click(ed.ok)
    interact(w.buttons['Move component'],move)
    assert CM.root(child)==w.item() and len(v.scene)==2
    assert (child.Shape.BoundBox.Center-A.Vector(21.5,45,9)).Length<1e-5
    w.dirty=False
    print('PASS END')
