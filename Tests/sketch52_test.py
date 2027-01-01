"""Regression for rigid moves with selected and face-attached sketches."""
from pathlib import Path
import traceback
import FreeCAD as A, model as M, body_pattern as BP, component_motion as CM, body_ops
from PySide6 import QtTest,QtCore as C,QtGui as G
V=A.Vector
T=QtTest.QTest

def run(w):
    w.dirty=False
    w.new()
    v=w.v
    def check(s,obj):
        w.pick(s.Name)
        assert v.notes.sketch==s
        for path in v.notes.paths:
            for p in (path[0],path[-1]):
                assert any((q.Point-V(*p)).Length<1e-5 for q in obj.Shape.Vertexes),(p,obj.Label)
    def shot(name):
        T.qWait(300)
        im=w.grab()
        painter=G.QPainter(im)
        painter.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        painter.end()
        assert im.save(str(Path(__file__).with_name(name+'52.png')))
    s=M.sketch(w.d)
    M.profile(s,'box',(80,45))
    pad=M.solid(s,False,8)
    h=M.sketch(w.d,face=M.topface(pad))
    M.profile(h,'circle',(22,16,10))
    cut=M.solid(h,True,10,False,True)
    w.changed(cut)
    v.view('iso')
    w.ribbon(6)
    w.pick(s.Name)
    T.qWait(300)
    errors=[]
    args=[120,50,35,30,0,65]
    def place():
        ed=w.edgeEditor
        try:
            ed.setValues(args)
            T.qWait(350)
            assert ed.apply.isEnabled(),ed.info.text()
            p=CM.transform(cut,args).multVec(V())
            assert (V(*v.notes.paths[0][0])-p).Length<1e-5
            T.mouseClick(ed.apply,C.Qt.LeftButton)
        except Exception:
            errors.append(traceback.format_exc())
            ed.reject()
    C.QTimer.singleShot(450,place)
    T.mouseClick(w.buttons['Move component'],C.Qt.LeftButton)
    assert not errors,errors
    moved=w.item()
    assert CM.ours(moved)
    check(s,moved)
    shot('Move')
    w.pick(h.Name)
    center=V(*v.notes.items[0][2])
    expected=CM.transform(cut,args).multVec(h.Placement.multVec(h.Geometry[0].Center))
    assert (expected-center).Length<1e-6
    w.editSketch()
    w.begin('Circle')
    a,b=v.notes.project(tuple(center))
    u,t=v.point(C.QPointF(a,v.GetRenderWindow().GetSize()[1]-1-b)/v.devicePixelRatioF())
    assert abs(u-22)<.01 and abs(t-16)<.01,(u,t)
    w.v.cancel()
    w.finishSketch()
    M.resize(s,9,96)
    w.changed(s)
    check(s,moved)
    assert s.Placement.Base.Length<1e-7
    name=moved.Name
    file=Path(__file__).with_name('Move52.FCStd')
    w.d.saveAs(str(file))
    w.dirty=False
    w.new()
    w.load(file,True)
    check(w.d.Sketch,w.d.getObject(name))
    print('PASS moved pad and pocket, model coordinates, resize, reopen',flush=True)
    w.dirty=False
    w.new()
    s=M.sketch(w.d)
    M.profile(s,'box',(80,45))
    pad=M.solid(s,False,8)
    cfg=dict(Axis=1,Degrees=45,Pivot=V(),UseCenter=True,Delta=V(100,30,12))
    BP.apply(w.d.Body,'Instance',cfg)
    w.changed(s)
    check(s,pad)
    moved=BP.apply(w.d.Body,'Move',dict(cfg,Keep=False))
    w.changed(moved)
    check(s,moved)
    w.history(False)
    check(s,pad)
    w.history(True)
    check(s,w.d.MoveBody)
    print('PASS linked copy, Move Rotate, undo, redo',flush=True)
    w.dirty=False
    w.new()
    s=M.sketch(w.d)
    M.profile(s,'box',(60,40))
    pad=M.solid(s,False,8)
    t=M.sketch(w.d,body=body_ops.new(w.d))
    t.Placement=A.Placement(V(90,0,0),A.Rotation())
    M.profile(t,'box',(20,10))
    part=M.solid(t,False,6)
    w.changed(t)
    w.ribbon(6)
    T.qWait(300)
    before=list(v.notes.paths[0])
    def cancel():
        ed=w.edgeEditor
        try:
            assert ed.obj==part
            ed.setValues(args)
            assert before!=v.notes.paths[0]
        except Exception:errors.append(traceback.format_exc())
        finally:ed.reject()
    C.QTimer.singleShot(450,cancel)
    T.mouseClick(w.buttons['Move component'],C.Qt.LeftButton)
    assert not errors and before==v.notes.paths[0],errors
    follower=CM.link(pad,part)
    leader=CM.apply(pad,args)
    w.changed(leader)
    check(s,leader)
    check(t,follower)
    w.dirty=False
    print('PASS END')
