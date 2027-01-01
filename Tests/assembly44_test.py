"""Desktop interaction on synthetic panels, no imported geometry."""
from pathlib import Path
import FreeCAD as A,Part
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import model as M,body_ops as B,face_mate as F
T=QtTest.QTest
V=A.Vector

def run(w):
    def click(b):T.mouseClick(b,C.Qt.LeftButton)
    def plate(x,y,h):
        s=M.sketch(w.d,body=B.new(w.d))
        M.profile(s,'box',(x,y))
        return M.solid(s,False,h)
    def shot(name):
        T.qWait(450)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(Path(__file__).with_name(name+'.png')))
    w.new()
    b=plate(100,60,3)
    a=plate(20,10,3)
    w.changed(b)
    w.v.view('iso')
    w.ribbon(6)
    errors=[]
    def fill():
        ed=W.QApplication.activeModalWidget() or w.edgeEditor
        try:
            for box,o in zip(ed.parts,[b,a]):box.setCurrentIndex(box.findData(o.Name))
            for i,(o,pos) in enumerate(((b,(100,30,1)),(a,(20,5,1)),(b,(50,60,1)),(a,(10,10,1)))):
                click(ed.selectors[2+i])
                ed.pick(o.Name,pos)
            ed.values[0].setValue(-5)
            ed.values[1].setValue(-2)
            T.qWait(350)
            assert ed.ok.isEnabled(),ed.info.text()
            shot('SideMate44')
            click(ed.ok)
        except Exception as e:
            errors.append(e)
            ed.reject()
    C.QTimer.singleShot(400,fill)
    click(w.buttons['Mate faces'])
    assert not errors,errors
    assert all(all(p) for p in F.guides(w.d.FaceMate))
    assert abs(w.d.FaceMate.Shape.BoundBox.XMax-95)<1e-6
    w.dirty=False
    w.new()
    b=plate(100,60,3)
    a=plate(80,3,35)
    a.Profile[0].Placement=A.Placement(V(10,20,3),A.Rotation(V(1,0,0),30))
    w.d.recompute()
    w.changed(a)
    w.v.view('iso')
    w.ribbon(6)
    click(w.buttons['Smart Joinery'])
    T.qWait(450)
    ed=w.edgeEditor
    edge=min((e.CenterOfMass.z,'Edge%d'%i) for i,e in enumerate(a.Shape.Edges,1) if e.Length>70)[1]
    face=next('Face%d'%i for i,f in enumerate(b.Shape.Faces,1) if f.normalAt(0,0).z>.99)
    for (_,combo),ref in zip(ed.pickers,[(a.Name,edge),(b.Name,face)]):
        combo.setCurrentIndex(next(i for i in range(combo.count()) if combo.itemData(i)==ref))
    T.qWait(550)
    assert ed.apply.isEnabled(),ed.info.text()
    shot('Angle44')
    click(ed.apply)
    M.resize(b,-1,4)
    assert abs(w.d.TabResult.Shape.BoundBox.ZMin+1.5)<1e-5
    assert abs(w.d.SlotResult.Shape.Volume-(24000-120*5/.866025403784))<1e-4
    w.changed(w.d.TabResult)
    w.v.view('iso')
    shot('AngleResult44')
    w.d.saveAs(str(Path(__file__).with_name('Angle44.FCStd')))
    w.dirty=False
    print('PASS END')
