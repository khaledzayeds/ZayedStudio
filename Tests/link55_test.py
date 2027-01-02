"""Exercise linked dimensions and in-position face mates on the six-body fixture."""
from pathlib import Path
import traceback
import Part,model as M,component_motion as CM,dimension_link as L,face_mate as F
from PySide6 import QtCore as C, QtGui as G, QtTest
T=QtTest.QTest
root=Path(__file__).parent

def run(w):
    w.dirty=False
    w.load(root/'House54.FCStd',True)
    d=w.d
    w.ribbon(6)
    def shot(name):
        T.qWait(200)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(root/(name+'55.png')))
    def execute(name,action):
        errors=[]
        def go():
            panel=w.edgeEditor
            try:
                action(panel)
                assert panel.apply.isEnabled(),panel.info.text()
                panel.apply.click()
                assert panel.accepted
            except Exception:
                errors.append(traceback.format_exc())
                panel.reject()
        C.QTimer.singleShot(450,go)
        T.mouseClick(w.buttons[name],C.Qt.LeftButton)
        assert not errors,errors
    dims={(row[0].Name,row[1].split('.')[-1]):row for row in L.fields(d)}
    width=dims['Sketch','Width']
    depth=dims['Sketch','Height']
    front=dims['Sketch001','Width']
    def link(panel):
        panel.boxes[0].setCurrentIndex(panel.items.index(width))
        panel.boxes[1].setCurrentIndex(panel.items.index(width))
        assert not panel.apply.isEnabled()
        panel.boxes[1].setCurrentIndex(panel.items.index(front))
        shot('Link')
    execute('Link dimensions',link)
    assert L.expression(front)
    assert not any(i==9 for i,*_ in M.dimensions(front[0]))
    L.set_link(front)
    assert not L.expression(front)
    L.set_link(front,width)
    try:L.set_link(width,front)
    except ValueError:pass
    else:raise AssertionError('cycle accepted')
    for src,num,key,r,k in [(width,2,'CenterX',.5,0),(width,3,'Width',1,0),
            (width,6,'Width',1,6),(depth,4,'Height',1,-6),(depth,5,'Height',1,-6),(depth,6,'Height',1,6)]:
        L.set_link(dims['Sketch%03d'%num,key],src,r,k)
    print('PASS dimensions, remove, cycle guard')
    parts=[o for o in d.Objects if CM.ours(o)]
    def face(o,z):
        return o,next('Face'+str(i) for i,f in enumerate(o.Shape.Faces,1)
                      if isinstance(f.Surface,Part.Plane) and abs(f.normalAt(0,0).z-z)<1e-7)
    fixed=face(parts[0],1)
    def mount(panel):
        for i,(o,key) in enumerate((fixed,face(parts[4],-1))):
            panel.parts[i].setCurrentIndex(panel.parts[i].findData(o.Name))
            panel.faces[i].setCurrentIndex(panel.faces[i].findData(key))
        panel.capture.click()
        assert all(panel.pairs[0])
        shot('Keep')
    w.pick(parts[0].Name)
    execute('Mate faces',mount)
    for p in [parts[1],parts[2],parts[3],parts[5]]:
        mobile=face(p,-1)
        values,pairs=F.capture(fixed,mobile)
        F.apply(fixed,mobile,values,pairs=pairs)
    print('PASS keep position')
    def verify(doc,x,y):
        objects=[o for o in w.visible_objects(doc) if o.Shape.Solids]
        assert len(objects)==6,[o.Label for o in objects]
        for i,o in enumerate(objects):
            for p in objects[:i]:assert o.Shape.common(p.Shape).Volume<1e-5
        shapes={o.Label.split(' · ')[-1]:o.Shape for o in objects}
        for label in ('Front','Back','Left','Right'):
            for ref in ('Base','Roof'):assert shapes[label].distToShape(shapes[ref])[0]<1e-6
        assert abs(shapes['Right'].BoundBox.XMax-x)<1e-5
        assert abs(shapes['Back'].BoundBox.YMax-y)<1e-5
        assert abs(shapes['Roof'].BoundBox.XMax-x-3)<1e-5
        assert abs(shapes['Roof'].BoundBox.YMax-y-3)<1e-5
        assert abs(doc.Sketch002.Geometry[0].Center.x-x/2)<1e-6
    verify(d,120,90)
    M.resize(width[0],9,175)
    M.resize(depth[0],10,112)
    verify(d,175,112)
    w.changed(parts[0])
    w.v.view('iso')
    shot('Linked')
    path=root/'House55.FCStd'
    d.saveAs(str(path))
    w.dirty=False
    w.new()
    w.load(path,True)
    verify(w.d,175,112)
    M.resize(w.d.Sketch,9,100)
    M.resize(w.d.Sketch,10,75)
    verify(w.d,100,75)
    w.dirty=False
    print('PASS END')
