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
    def face(view):
        v.view(view)
        T.mouseClick(v,Q.LeftButton,Q.NoModifier,v.rect().center())
        print('PICK',view,w.face,flush=True)
        assert w.face
    def drawCircle():
        w.buttons['Circle'].click()
        c=v.rect().center();drag(c,c+C.QPoint(16,0))
        s=w.item()
        assert s.TypeId=='Sketcher::SketchObject'
        return s
    def preview(cut,length,accept,through=False):
        errors=[];values=[]
        def enter():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:
                assert isinstance(dlg,Depth)
                dlg.length.setValue(length);dlg.all.setChecked(through)
                T.qWait(220)
                assert dlg.ok.isEnabled(),dlg.info.text()
                values.append(dlg.result.Volume)
                if accept:dlg.ok.click()
                else:dlg.reject()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(250,enter)
        w.solid(cut)
        assert not errors,errors
        return values[0]
    try:
        print('TEST',w.windowTitle(),v.size())
        face('top')
        s=drawCircle()
        old=w.d.ZLoft.Shape.Volume
        estimate=preview(True,8,True)
        assert abs(w.item().Shape.Volume-estimate)<.001 and estimate<old
        print('PASS Loft cut',estimate)
        w.dirty=False;w.new();w.buttons['Rectangle'].click()
        c=v.rect().center()
        drag(c-C.QPoint(150,95),c+C.QPoint(150,95))
        count=len(w.d.Objects);estimate=preview(False,55,False)
        assert len(w.d.Objects)==count and not v.solidPreview
        preview(False,55,True)
        assert abs(w.item().Shape.Volume-estimate)<.001
        print('PASS cancel and pad')
        face('right')
        shot('face-selected')
        s=drawCircle()
        print('SUPPORT',s.Placement,s.AttachmentSupport)
        expected=estimate-s.Shape.Wires[0].Length**2/(4*math.pi)*24
        result=preview(True,24,True)
        assert abs(result-expected)<.01 and abs(w.item().Shape.Volume-result)<.01
        print('PASS side cut',result)
        face('top')
        s=drawCircle()
        result=preview(True,10,True,True)
        assert abs(result-w.item().Shape.Volume)<.01
        print('PASS top through',result)
        fn=root/'Side-and-Top.FCStd'
        w.d.saveAs(str(fn));w.dirty=False;w.new();w.load(fn,True)
        assert abs(w.item().Shape.Volume-result)<.01
        w.language();shot('face-result');w.language()
        face('front')
        w.testing=False
        print('PASS END')
    except Exception:
        traceback.print_exc()
        w.testing=False
