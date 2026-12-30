"""Desktop acceptance: editable curved sections, thickness and radial instances."""
from PySide6 import QtWidgets as W, QtCore as C,QtTest,QtGui as G
from pathlib import Path
import traceback
import FreeCAD as A,Part
import model as M
T=QtTest.QTest
root=Path(__file__).parent

def run(w):
    v=w.v
    def fresh():
        w.dirty=False
        w.new()
    def shot(name):
        T.qWait(180)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/(name+'.png')))
    def pick(point):
        x,y=v.notes.project(point)
        k=v.devicePixelRatioF()
        pos=C.QPoint(round(x/k),round((v.GetRenderWindow().GetSize()[1]-1-y)/k))
        T.mouseClick(v,C.Qt.LeftButton,pos=pos)
        T.qWait(110)
    def command(tab,key,configure):
        errors=[]
        w.ribbon(tab)
        def enter():
            dlg=getattr(w,'edgeEditor',None)
            try:
                assert dlg and dlg.ready
                configure(dlg)
                assert dlg.apply.isEnabled(),dlg.info.text()
                T.mouseClick(dlg.apply,C.Qt.LeftButton)
                assert not dlg.isVisible()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(420,enter)
        T.mouseClick(w.buttons[key],C.Qt.LeftButton)
        assert not errors,errors
        print('PASS',key,flush=True)
        return w.item()
    fresh()
    def section(x,width,z,rise):
        def draw(dlg):
            add=next(b for b in dlg.findChildren(W.QPushButton) if 'Add XYZ' in b.text())
            for y,h in [(-width,z+rise),(0,z-rise),(width,z+rise)]:
                dlg.number.setCurrentIndex(len(dlg.points))
                for f,n in zip(dlg.fields,(x,y,h)):f.setValue(n)
                T.mouseClick(add,C.Qt.LeftButton)
            dlg.frameView('fit')
            T.qWait(280)
        return command(2,'Bezier',draw)
    curves=[section(*p) for p in [(5,1,0,.25),(22,10,8,3),(43,18,11,4),(58,14,7,2),(64,2,9,.2)]]
    def loft(dlg):
        add=next(b for b in dlg.findChildren(W.QPushButton) if 'Section' in b.text() and '+' in b.text())
        for i,c in enumerate(curves):
            if i>=2:T.mouseClick(add,C.Qt.LeftButton)
            dlg.rows[i].setCurrentIndex(1+dlg.options.index(c))
        dlg.frameView('iso')
        T.qWait(350)
    surface=command(3,'Surface loft',loft)
    def thicken(dlg):
        dlg.depth.setValue(.8)
        dlg.reverse.setChecked(True)
        T.qWait(450)
        assert dlg.apply.isEnabled(),dlg.info.text()
        dlg.reverse.setChecked(False)
        T.qWait(450)
        dlg.frameView('iso')
        shot('Thickness39')
    solid=command(3,'Thicken',thicken)
    assert solid.SignedThickness==.8 and solid.Shape.isValid() and len(solid.Shape.Solids)==1
    def circular(dlg):
        dlg.fields['Count'].setValue(5)
        T.qWait(700)
    ring=command(7,'Circular pattern',circular)
    assert len(ring.Shape.Solids)==5 and ring.Shape.isValid()
    v.view('iso')
    v.view('fit')
    shot('Petals39')
    initial=solid.Shape.Volume
    import zayed_forms as F
    points=list(curves[2].Points)
    points[1]=A.Vector(43,0,3)
    F.change(w.d,'Bezier',points=points,obj=curves[2])
    assert abs(initial-solid.Shape.Volume)>.1
    assert all(abs(q.Volume-solid.Shape.Volume)<.001 for q in ring.Shape.Solids)
    print('PASS individual volumes',initial,solid.Shape.Volume,flush=True)
    def stem(dlg):
        add=next(b for b in dlg.findChildren(W.QPushButton) if 'Add XYZ' in b.text())
        for x,z in [(0,-55),(2,-55),(2,-9),(4,-5),(8,-2),(9,3),(7,6),(4,8),(0,9)]:
            dlg.number.setCurrentIndex(len(dlg.points))
            for f,n in zip(dlg.fields,(x,0,z)):f.setValue(n)
            T.mouseClick(add,C.Qt.LeftButton)
        dlg.closed.setChecked(True)
        T.qWait(300)
    profile=command(2,'Polyline 3D',stem)
    def revolve(dlg):
        dlg.rows[0].setCurrentIndex(1+dlg.options.index(profile))
        dlg.axis.setCurrentText('Z')
        T.qWait(300)
    core=command(0,'Revolve',revolve)
    def join(dlg):
        assert set(dlg.args()[1:])=={ring,core}
        T.qWait(350)
    flower=command(7,'Union',join)
    assert flower.Shape.isValid() and len(flower.Shape.Solids)==1
    name=flower.Name
    volume=flower.Shape.Volume
    v.view('iso')
    v.view('fit')
    shot('Flower39')
    path=root/'Petals39.FCStd'
    w.d.saveAs(str(path))
    fresh()
    w.load(path,True)
    obj=w.d.getObject(name)
    assert obj.Shape.isValid() and abs(obj.Shape.Volume-volume)<.001 and len(obj.Shape.Solids)==1
    assert w.visible_objects(w.d)==[obj]
    print('PASS petal rebuild and reopen',initial,volume)
    w.testing=False
