"""Qt integration test. Optional private image is never copied into the repository."""
from pathlib import Path
from unittest.mock import patch
import os, tempfile, traceback
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
T=QtTest.QTest
Q=C.Qt

def run(w):
    errors=[]
    def click(b):
        W.QApplication.processEvents()
        assert b.isEnabled() and b.isVisible(),b.text()
        T.mouseClick(b,Q.LeftButton)
    def modal(key,fn):
        def act():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            try:fn(dlg)
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(400,act)
        click(w.buttons[key])
        assert not errors,errors
    def calibrate(d):
        v=d.canvas
        rect=v.sceneRect()
        for k in (.25,.75):
            T.mouseClick(v.viewport(),Q.LeftButton,Q.NoModifier,v.mapFromScene(C.QPointF(rect.width()*k,rect.height()/2)))
        assert d.distance.isEnabled()
        d.distance.selectAll()
        T.keyClicks(d.distance,'100')
        T.keyClick(d.distance,Q.Key_Tab)
        assert abs(d.widthMM.value()-200)<2,d.widthMM.value()
        click(d.ok)
    def depth(d):
        d.length.setValue(3)
        T.qWait(300)
        click(d.ok)
    try:
        w.dirty=False
        w.new()
        w.ribbon(1)
        w.planes.setCurrentIndex(1)
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
            path=os.environ.get('STUDIO_PICTURE')
            if not path:
                path=str(Path(temp)/'test.png')
                im=G.QImage(500,500,G.QImage.Format_RGB32)
                im.fill(Q.white)
                painter=G.QPainter(im)
                painter.setPen(G.QPen(Q.blue,5))
                painter.drawEllipse(110,90,280,320)
                painter.end()
                assert im.save(path)
            with patch.object(W.QFileDialog,'getOpenFileName',return_value=(path,'')):
                modal('Picture',calibrate)
            s=w.editing()
            assert s and w.v.picture and s.GeometryCount==0
            print('PASS calibration',s.TraceWidth,flush=True)
            width=s.TraceWidth
            w.v.cam.Zoom(1.25)
            scale=w.v.cam.GetParallelScale()
            click(w.buttons['Spline'])
            assert abs(w.v.cam.GetParallelScale()-scale)<1e-6
            points=[(-17,40),(-22,45),(-27,46),(-32,43),(-33,37),(-29,33),(-23,34),(-17,40)] if os.environ.get('STUDIO_PICTURE') else [
                (-56,0),(-40,45),(0,64),(40,45),(56,0),(40,-45),(0,-64),(-40,-45),(-56,0)]
            for x,y in points:
                a,b=w.v.notes.project((x,y,0))
                pt=C.QPoint(round(a),round(w.v.height()-1-b))
                T.mouseMove(w.v,pt,40)
                T.mouseClick(w.v,Q.LeftButton,Q.NoModifier,pt)
            assert s.GeometryCount==1 and w.v.picture and s.Shape.Wires[0].isClosed()
            T.qWait(300)
            im=w.grab()
            painter=G.QPainter(im)
            painter.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
            painter.end()
            assert im.save(str(Path(temp).parent/('PicturePrivate.png' if os.environ.get('STUDIO_PICTURE') else 'Picture42.png')))
            click(w.buttons['Finish'])
            assert w.v.picture is None
            modal('Extrude',depth)
            volume=w.d.Pad.Shape.Volume
            assert volume>0 and w.d.Pad.Shape.isValid()
            file=Path(temp)/'Trace.FCStd'
            w.d.saveAs(str(file))
            w.dirty=False
            w.new()
            w.load(file,True)
            w.pick('Sketch')
            w.editSketch()
            assert w.v.picture and w.item().TraceWidth==width
            def adjust(d):
                d.angle.setValue(30)
                d.opacity.setValue(22)
                d.x.setValue(15)
                click(d.ok)
            modal('Picture',adjust)
            assert w.item().TraceAngle==30 and abs(w.d.Pad.Shape.Volume-volume)<1e-5
            assert w.v.pictureHidden
            click(w.buttons['Finish'])
            assert not w.v.pictureHidden and w.v.picture is None
            print('PASS END picture, spline, pad, reopen, edit',volume,flush=True)
            w.dirty=False
            w.new()
    finally:w.testing=False
