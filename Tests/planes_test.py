"""Desktop test for reference geometry and associative conversion."""
from pathlib import Path
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import traceback

root=Path(__file__).parent
T=QtTest.QTest
Q=C.Qt


def run(w):
    errors=[]
    def click(b):
        W.QApplication.processEvents()
        assert b.isVisible() and b.isEnabled(), b.text()
        T.mouseClick(b,Q.LeftButton)
    def dim(name,value):
        s=w.item()
        i=next(i for i,c in enumerate(s.Constraints) if c.Name==name)
        field=w.inputs[i]
        btn=next(b for j in range(w.fields.indexOf(field)+1,w.fields.count())
                 if isinstance(b:=w.fields.itemAt(j).widget(),W.QPushButton) and b.text()=='Apply')
        w.inspector.ensureWidgetVisible(field)
        click(field)
        field.selectAll()
        T.keyClicks(field,str(value))
        w.inspector.ensureWidgetVisible(btn)
        click(btn)
        assert abs(s.Constraints[i].Value-value)<1e-5,(name,s.Constraints[i].Value)
    def point(x,y,z=0):
        a,b=w.v.notes.project((x,y,z))
        return C.QPoint(round(a),round(w.v.height()-1-b))
    def modal(name,fill):
        def act():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                fill(dlg)
                assert not dlg.isVisible()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(350,act)
        click(w.buttons[name])
        assert not errors,errors
    def depth(dlg):
        dlg.length.setValue(3)
        T.qWait(350)
        assert dlg.ok.isEnabled(),dlg.info.text()
        click(dlg.ok)
    def shot(name):
        T.qWait(220)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(root/(name+'.png')))
    def plane(dlg):
        dlg.offset.setValue(12)
        T.qWait(260)
        assert dlg.apply.isEnabled(),dlg.info.text()
        dlg.frameView('iso')
        shot('Offset41')
        click(dlg.apply)
    def project(dlg):
        dlg.frameView('top')
        T.mouseClick(w.v,Q.LeftButton,Q.NoModifier,point(40,30,3))
        T.qWait(230)
        assert dlg.apply.isEnabled(),dlg.info.text()
        click(dlg.apply)
    def angle(dlg):
        dlg.mode.setCurrentIndex(1)
        dlg.frameView('top')
        T.mouseClick(w.v,Q.LeftButton,Q.NoModifier,point(55,.2,18))
        T.qWait(230)
        assert dlg.apply.isEnabled(),dlg.info.text()
        dlg.frameView('iso')
        shot('Angle41')
        click(dlg.apply)
    try:
        w.dirty=False
        w.new()
        w.ribbon(1)
        w.planes.setCurrentIndex(1)
        click(w.buttons['Rectangle'])
        T.mousePress(w.v,Q.LeftButton,Q.NoModifier,point(0,0))
        T.mouseMove(w.v,point(110,60),40)
        T.mouseRelease(w.v,Q.LeftButton,Q.NoModifier,point(110,60))
        print('Mouse dimensions',w.item().Shape.BoundBox,[(i,c.Name) for i,c in enumerate(w.item().Constraints)])
        dim('Width',110)
        dim('Height',60)
        click(w.buttons['Finish'])
        modal('Extrude',depth)
        w.v.view('top')
        T.qWait(250)
        T.mouseClick(w.v,Q.LeftButton,Q.NoModifier,point(30,25,3))
        assert w.face
        W.QApplication.processEvents()
        modal('Reference plane',plane)
        assert w.editing() and abs(w.item().Placement.Base.z-15)<1e-6
        modal('Convert entities',project)
        assert w.editing() and len(w.item().Shape.Wires)==1
        click(w.buttons['Finish'])
        modal('Extrude',depth)
        assert abs(w.d.Pad001.Shape.Volume-w.d.Pad.Shape.Volume)<1e-5
        print('PASS linked parallel body')
        w.v.view('top')
        T.mouseClick(w.v,Q.LeftButton,Q.NoModifier,point(55,20,18))
        T.qWait(250)
        assert w.face and w.face[0]=='Pad001',w.face
        modal('Reference plane',angle)
        assert w.editing()
        f=w.item().Placement
        from FreeCAD import Vector
        def local(x,y):return point(*tuple(f.multVec(Vector(x,y,0))))
        click(w.buttons['Rectangle'])
        T.mousePress(w.v,Q.LeftButton,Q.NoModifier,local(-25,-32))
        T.mouseMove(w.v,local(25,0),40)
        T.mouseRelease(w.v,Q.LeftButton,Q.NoModifier,local(25,0))
        click(w.buttons['Finish'])
        modal('Extrude',depth)
        assert len(w.v.scene)==3
        w.pick(w.d.Sketch.Name)
        dim('Width',140)
        print('Resized',w.d.Pad.Shape.BoundBox,w.d.Pad001.Shape.BoundBox)
        w.pick(w.d.Pad002.Name)
        assert abs(w.d.Pad001.Shape.Volume-140*60*3)<.01
        w.v.view('iso')
        shot('Planes41')
        path=root/'Planes41.FCStd'
        w.d.saveAs(str(path))
        w.dirty=False
        w.new()
        w.load(path,True)
        assert len(w.v.scene)==3 and w.d.Pad002.Shape.isValid()
        w.pick(w.d.StudioPlane.Name)
        print('PASS END',w.d.Pad002.Shape.Volume,flush=True)
    finally:w.testing=False
