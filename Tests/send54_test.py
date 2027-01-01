"""Six-panel training model. Source sketches are fixtures, panels use Qt events."""
from pathlib import Path
import traceback
from PySide6 import QtCore as C, QtGui as G, QtTest
import model as M, body_ops, component_motion as CM, send_ui
T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent

def run(w):
    w.dirty=False
    w.new()
    v=w.v
    d=w.d
    def shot(name):
        T.qWait(250)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/(name+'54.png')))
    def execute(button,action):
        errors=[]
        def go():
            panel=w.edgeEditor
            try:action(panel)
            except Exception:
                errors.append(traceback.format_exc())
                panel.reject()
        C.QTimer.singleShot(350,go)
        T.mouseClick(button,Q.LeftButton)
        assert not errors,errors
    dims=[(120,90),(120,60),(120,60),(60,84),(60,84),(126,96)]
    poses=[[0]*6,[0,-28.5,31.5,90,0,0],[0,58.5,31.5,90,0,0],
           [-28.5,3,31.5,0,90,0],[88.5,3,31.5,0,90,0],[-3,-3,63,0,0,0]]
    for i,(size,name) in enumerate(zip(dims,['Base','Front','Back','Left','Right','Roof'])):
        s=M.sketch(d,body=body_ops.new(d) if i else None)
        M.owner(s).Label=name
        M.profile(s,'box',size)
        pad=M.solid(s,False,3)
        if i==1:
            h=M.sketch(d,face=M.topface(pad))
            M.profile(h,'circle',(60,30,26))
            M.solid(h,True,4,False,True)
    w.changed(pad)
    w.ribbon(0)
    v.view('iso')
    d.saveAs(str(root/'HouseStart54.FCStd'))
    def group(panel):
        panel.mode.setCurrentIndex(1)
        panel.select(False)
        assert not panel.apply.isEnabled()
        for b in list(panel.checks)[:2]:panel.checks[b].click()
        assert panel.apply.isEnabled()
        panel.apply.click()
    execute(w.send[0],lambda panel:panel.reject())
    assert len(send_ui.candidates(d))==6 and w.tab==0
    execute(w.send[0],group)
    assert len(send_ui.candidates(d))==4
    leader=w.item()
    assert len(CM.branch(leader))==2
    CM.apply(leader,[15,0,0,0,0,0])
    assert abs(CM.branch(leader)[1].Shape.BoundBox.XMin-15)<.001
    w.history(False)
    w.history(False)
    assert len(send_ui.candidates(d))==6
    print('PASS subset, rigid movement and undo')
    w.ribbon(0)
    def separate(panel):
        assert len(panel.selected())==6
        shot('Send')
        panel.apply.click()
    execute(w.send[0],separate)
    assert w.tab==6 and not send_ui.candidates(d)
    objects=[o for o in d.Objects if CM.ours(o)]
    assert len(objects)==6
    for i,obj in enumerate(objects[1:],1):
        w.pick(obj.Name)
        def move(panel):
            assert panel.obj==obj
            panel.setValues(poses[i])
            T.qWait(350)
            assert panel.apply.isEnabled(),panel.info.text()
            if i==1:shot('Position')
            panel.apply.click()
        execute(w.buttons['Move component'],move)
        if i==4:
            v.view('iso')
            shot('Walls')
    v.view('iso')
    shot('House')
    def verify(doc):
        parts=[o for o in w.visible_objects(doc) if o.Shape.Solids]
        assert len(parts)==6,[o.Label for o in parts]
        bounds=[(0,0,0,120,90,3),(0,0,3,120,3,63),(0,87,3,120,90,63),
                (0,3,3,3,87,63),(117,3,3,120,87,63),(-3,-3,63,123,93,66)]
        for j,a in enumerate(parts):
            box=a.Shape.BoundBox
            assert all(abs(x-y)<1e-5 for x,y in zip(
                (box.XMin,box.YMin,box.ZMin,box.XMax,box.YMax,box.ZMax),bounds[j])),box
            for b in parts[:j]:assert a.Shape.common(b.Shape).Volume<1e-5
        for a in parts[1:5]:
            assert a.Shape.distToShape(parts[0].Shape)[0]<1e-6
            assert a.Shape.distToShape(parts[-1].Shape)[0]<1e-6
    verify(d)
    print('PASS placement and contacts')
    path=root/'House54.FCStd'
    d.saveAs(str(path))
    w.dirty=False
    w.new()
    w.load(path,True)
    verify(w.d)
    M.resize(w.d.Sketch,9,125)
    assert abs(next(o for o in w.d.Objects if CM.ours(o)).Shape.Volume-125*90*3)<.01
    w.dirty=False
    print('PASS END')
