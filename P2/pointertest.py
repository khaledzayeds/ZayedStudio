"""Isolated, opt-in Qt integration test. No direct creation of CAD geometry."""
from studio import App,Gui,W,C,Q,M,root
from PySide6.QtTest import QTest
from PySide6.QtGui import QMouseEvent
import math,traceback,time,os
start=time.perf_counter()
def log(*args):
    with (root/'pointer.log').open('a',encoding='utf8') as out: print(round(time.perf_counter()-start,3),*args,file=out)
def wait(ms=190):QTest.qWait(ms)
def tap(widget,pos=None):
    if not widget or not widget.isVisible():raise RuntimeError('Hidden control '+str(widget))
    QTest.mouseClick(widget,Q.LeftButton,Q.NoModifier,pos if pos is not None else widget.rect().center())
    wait()
def viewport():
    areas=[w for w in z.win.findChildren(W.QGraphicsView) if w.isVisible() and w.width()>300]
    log('viewport',[(w.metaObject().className(),w.width(),w.height()) for w in areas])
    if not areas:
        large=[w for w in z.win.findChildren(W.QWidget) if w.isVisible() and w.width()>300 and w.height()>250]
        log('available',[(w.metaObject().className(),w.objectName(),w.width()) for w in large])
        return next(w for w in large if w.inherits('QOpenGLWidget'))
    return max(areas,key=lambda w:w.width()).viewport()
def point(w,x,y):
    pos=C.QPoint(round(w.width()*x),round(w.height()*y))
    ev=QMouseEvent(C.QEvent.MouseMove,C.QPointF(pos),C.QPointF(w.mapToGlobal(pos)),Q.NoButton,Q.NoButton,Q.NoModifier)
    W.QApplication.sendEvent(w,ev)
    wait(100)
    tap(w,pos)
def form():
    dlg=W.QApplication.activeModalWidget()
    if not dlg:return
    log('dialog',dlg.windowTitle())
    box=dlg.findChild(W.QDialogButtonBox)
    if box:
        btn=box.button(W.QDialogButtonBox.Ok)
        if btn and btn.isEnabled():tap(btn);return
    QTest.keyClick(dlg,Q.Key_Return)
def tool(key,dialog=False):
    log('click',key)
    if dialog:C.QTimer.singleShot(400,form)
    tap(z.toolmap[key])
def photo(tag):
    wait(230)
    z.win.grab().save(str(root/('Test-'+tag+'.png')))
def run(obj):
    global z
    z=obj
    z.testing=True
    d=App.ActiveDocument
    assert not d.Objects
    log('BEGIN',d.Name)
    try:
        tool('New Sketch',True)
        wait(550)
        assert z.editing()
        log('camera',Gui.activeDocument().activeView().getCamera())
        log('docks',[(a.objectName(),a.isVisible()) for a in z.win.findChildren(W.QDockWidget)])
        tool('Rectangle')
        w=viewport()
        point(w,.32,.34); point(w,.69,.66)
        QTest.keyClick(w,Q.Key_Escape);wait()
        photo('rect')
        log('rectangle',d.Sketch.GeometryCount)
        assert d.Sketch.GeometryCount==4
        tool('Finish')
        tool('Extrude',True)
        wait(550)
        p=d.Pad
        assert p.Shape.Volume>0
        log('volume',p.Shape.Volume,p.Shape.BoundBox)
        w=viewport()
        point(w,.50,.48)
        sel=Gui.Selection.getSelectionEx()
        log('selection',[(s.ObjectName,s.SubElementNames) for s in sel])
        assert sel and sel[0].SubElementNames
        face=p.Shape.getElement(sel[0].SubElementNames[0])
        assert face.normalAt(0,0).z>.99,face.normalAt(0,0)
        tap(z.tabs.itemAt(1).widget())
        tool('New Sketch')
        wait(650)
        tool('Circle')
        w=viewport()
        point(w,.54,.54);point(w,.59,.54)
        QTest.keyClick(w,Q.Key_Escape);wait()
        photo('circle')
        assert d.Sketch001.GeometryCount==1
        tool('Finish')
        tool('Cut',True)
        assert 0<d.Pocket.Shape.Volume<p.Shape.Volume
        log('cut',d.Pocket.Shape.Volume)
        for name,val in [('Pad',14),('Pocket',7)]:
            node=z.nodes[name].child(0)
            z.tree.scrollToItem(node)
            wait()
            tap(z.tree.viewport(),z.tree.visualItemRect(node).center())
            assert z.selected==name
            spin=z.inputs[-1]
            tap(spin.lineEdit());spin.selectAll()
            QTest.keyClicks(spin.lineEdit(),str(val))
            tap(z.applyButtons[-1])
            assert abs(d.getObject(name).Length.Value-val)<1e-5
            log('updated',name,val)
        dims=d.Pad.Shape.BoundBox
        expected=dims.XLength*dims.YLength*14-math.pi*d.Sketch001.Geometry[0].Radius**2*7
        log('expected vs actual',expected,d.Pocket.Shape.Volume)
        assert abs(d.Pocket.Shape.Volume-expected)<.001
        path=root/('Mouse-'+str(time.time_ns())+'.FCStd')
        d.saveAs(str(path))
        photo('result')
        log('PASS',path,expected)
        App.closeDocument(d.Name)
        z.new()
        photo('blank')
    except Exception:
        log(traceback.format_exc())
        photo('failure')
        if os.getenv('ZAYED_TEST')=='pointer' and list(App.listDocuments())==[d.Name] and not d.FileName:
            if z.editing():Gui.activeDocument().resetEdit()
            App.closeDocument(d.Name)
            C.QTimer.singleShot(600,z.win.close)
    finally:
        z.testing=False
        log('END')
