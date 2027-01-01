"""Pick two faces with real Qt mouse events, preview, apply and edit."""
from pathlib import Path
from PySide6 import QtCore as C, QtWidgets as W, QtGui as G, QtTest
import FreeCAD as A, model as M, body_ops, slot_mate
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
        ed.which.setCurrentIndex(1)
        pick(48,21.5,18)
        pick(19,10,3)
        assert ed.ok.isEnabled(),ed.info.text()
        ed.minimum.setValue(.3)
        T.qWait(350)
        assert not ed.ok.isEnabled()
        ed.minimum.setValue(.1)
        T.qWait(350)
        assert ed.ok.isEnabled() and v.solidPreview,ed.info.text()
        click(ed.ok)
    interact(w.buttons['Slot mate'],create)
    o=w.item()
    assert slot_mate.ours(o) and len(v.scene)==2
    assert (o.Shape.BoundBox.Center-A.Vector(14,10,-6)).Length<.0001
    v.view('iso')
    def edit():
        ed=w.edgeEditor
        ed.offset.setValue(1)
        T.qWait(400)
        assert ed.ok.isEnabled(),ed.info.text()
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(Path(__file__).with_name('Slot47.png')))
        click(ed.ok)
    interact(next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()=='Edit slot mate'),edit)
    assert abs(o.Shape.BoundBox.ZMax-4)<1e-5
    w.dirty=False
    print('PASS END')
