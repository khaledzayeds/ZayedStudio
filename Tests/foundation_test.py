from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import FreeCAD as A, traceback, math
from pathlib import Path
from depth_dialog import Depth
import face_ops as O
T=QtTest.QTest;Q=C.Qt
root=Path(__file__).parent
def run(w):
    v=w.v
    def shot(n):
        W.QApplication.processEvents();v.draw();T.qWait(180)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/(n+'.png')))
    def drag(a,b):
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,b,15);T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
    def click(widget):
        W.QApplication.processEvents()
        assert widget.isEnabled() and widget.isVisible(),widget
        T.mouseClick(widget,Q.LeftButton)
    def action(name):
        click(w.buttons[name])
    def bar(layout,label):
        click(next(b for b in (layout.itemAt(i).widget() for i in range(layout.count())) if isinstance(b,W.QPushButton) and b.text()==w.t(label)))
    def point(x,y,z=0):
        a,b=v.notes.project((x,y,z))
        pt=C.QPoint(round(a),round(v.height()-1-b))
        assert v.rect().contains(pt),pt
        return pt
    def node(name,double=False):
        tree=w.tree
        pt=tree.visualItemRect(w.nodes[name]).center()
        T.mouseClick(tree.viewport(),Q.LeftButton,Q.NoModifier,pt)
        if double:T.mouseDClick(tree.viewport(),Q.LeftButton,Q.NoModifier,pt)
    def dim(name,value):
        s=w.item()
        i=next(i for i,c in enumerate(s.Constraints) if c.Name==name)
        field=w.inputs[i]
        btn=w.fields.itemAt(w.fields.indexOf(field)+1).widget()
        w.inspector.ensureWidgetVisible(btn)
        click(field)
        field.selectAll()
        T.keyClicks(field,str(value))
        click(btn)
        assert abs(s.Constraints[i].Value-value)<1e-5,(name,s.Constraints[i].Value)
    def extrude(length):
        errors=[]
        def accept():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                assert isinstance(dlg,Depth)
                dlg.length.selectAll()
                T.keyClicks(dlg.length,str(length))
                T.qWait(320)
                assert dlg.ok.isEnabled(),dlg.info.text()
                click(dlg.ok)
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(400,accept)
        action('Extrude')
        assert not errors,errors
    def volume(expected):
        actual=w.d.Body.Shape.Volume
        print('volume',actual,flush=True)
        assert abs(actual-expected)<.01
    def snapshot():
        return [(o.Name,o.Label,[(c.Type,c.Name,c.First,c.Second,c.FirstPos,c.SecondPos,round(c.Value,6)) for c in getattr(o,'Constraints',[])],getattr(getattr(o,'Length',None),'Value',None)) for o in w.d.Body.Group]
    try:
        bar(w.head,'New/جديد')
        w.raise_()
        w.activateWindow()
        T.qWait(300)
        T.mouseClick(w.planes,Q.LeftButton,Q.NoModifier,C.QPoint(8 if w.ar else w.planes.width()-8,w.planes.height()//2))
        T.qWait(150)
        lst=w.planes.view()
        target=lst.visualRect(lst.model().index(1,0)).intersected(lst.viewport().rect()).center()
        assert lst.isVisible() and lst.viewport().rect().contains(target),(lst.isVisible(),lst.viewport().rect(),target,w.planes.geometry(),w.planes.isEnabled())
        T.mouseMove(lst.viewport(),target,40)
        T.qWait(450)
        T.mouseClick(lst.viewport(),Q.LeftButton,Q.NoModifier,target,60)
        T.qWait(100)
        assert w.plane=='XY',w.plane
        action('Rectangle')
        drag(point(0,0),point(200,100))
        assert w.editing()
        dim('Width',200);dim('Height',100)
        print('rectangle',flush=True)
        for i,(x,y) in enumerate([(25,20),(175,20),(25,80),(175,80)]):
            action('Circle')
            drag(point(x,y),point(x+5,y))
            dim('Diameter'+(str(i+1) if i else ''),8)
        assert w.d.Sketch.GeometryCount==8
        for i,(x,y) in enumerate([(25,20),(175,20),(25,80),(175,80)],4):
            center=w.d.Sketch.getPoint(i,3)
            assert abs(center.x-x)<1e-6 and abs(center.y-y)<1e-6,(center,x,y)
        assert len(w.inputs)==3
        shot('Foundation-Sketch')
        action('Finish')
        extrude(10)
        volume(197989.38)
        shot('Foundation-Pad')
        node('Sketch',True)
        assert w.editing()
        center=w.item().getPoint(7,3)
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,point(center.x+4,center.y))
        assert v.notes.selection==('Geometry',7),(v.notes.selection,v.size())
        T.keyClick(v,Q.Key_Delete)
        assert w.d.Sketch.GeometryCount==7 and len(w.d.Sketch.Constraints)==21
        volume(198492.04)
        dim('Width',300)
        volume(298492.04)
        action('Finish')
        bar(w.views,'Front/أمامي')
        y=w.d.Pad.Shape.BoundBox.YMin
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,point(150,y,5))
        assert w.face
        action('Rectangle')
        drag(point(100,y,1),point(200,y,9))
        dim('Width',100);dim('Height',8)
        action('Finish')
        extrude(40)
        volume(330492.04)
        node('Sketch')
        dim('Width',250)
        volume(280492.04)
        assert abs(w.d.Body.Shape.BoundBox.YMin-y+40)<.01
        assert w.d.Sketch001.AttachmentSupport[0][0]==w.d.Pad
        node('Pad001')
        before=snapshot()
        T.keyClick(w.tree,Q.Key_Delete)
        assert w.d.getObject('Pad001') is None
        volume(248492.04)
        bar(w.head,'↶')
        volume(280492.04)
        assert before==snapshot()
        path=root/'Foundation.FCStd'
        # Supply the test filename without interacting with the system file picker.
        w.output=lambda ext:str(path)
        try:bar(w.head,'Save/حفظ')
        finally:del w.output
        assert not w.dirty
        bar(w.head,'New/جديد')
        assert not w.d.Objects
        w.load(path,True)
        assert before==snapshot()
        volume(280492.04)
        node('Pad001')
        shot('Foundation-Shelf')
        print('PASS END',flush=True)
    except Exception:traceback.print_exc()
    finally:w.testing=False
