"""Facade study from a blank document, through Qt pointer events."""
from pathlib import Path
import traceback
from PySide6 import QtCore as C, QtWidgets as W, QtTest, QtGui as G



T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent

def run(w):
    v=w.v
    w.new()
    w.ribbon(0)
    def click(b):
        T.qWait(130)
        assert b.isVisible() and b.isEnabled(),b.text()
        T.mouseClick(b,Q.LeftButton)
        T.qWait(180)
    def execute(b,fn):
        errors=[]
        def go():
            panel=getattr(w,"edgeEditor",None) or W.QApplication.activeModalWidget()
            try:fn(panel)
            except Exception:
                errors.append(traceback.format_exc())
                if panel:panel.reject()
        C.QTimer.singleShot(500,go)
        click(b)
        assert not errors,errors
    def shot(name):
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/(name+'58.png')))
    def point(x,y,z=0):
        v.r.SetWorldPoint(x,y,z,1)
        v.r.WorldToDisplay()
        a,b,_=v.r.GetDisplayPoint()
        scale=v.devicePixelRatioF()
        pos=C.QPoint(round(a/scale),round((v.GetRenderWindow().GetSize()[1]-1-b)/scale))
        assert v.rect().contains(pos),pos
        return pos
    def depth(panel):
        panel.length.setValue(3)
        T.qWait(400)
        click(panel.apply)
    def outline(vertices):
        click(w.rowTools[1,'Line'])
        for x,y in vertices+[vertices[0]]:
            p=point(x,y)
            T.mouseMove(v,p,20)
            T.mouseClick(v,Q.LeftButton,Q.ShiftModifier,pos=p)
            T.qWait(45)
        T.qWait(100)
        print('loop',w.item().Name,getattr(w.item(),'GeometryCount',0),w.pencil.tool,flush=True)
    outline([(0,0),(100,0),(100,50),(50,80),(0,50)])
    for x in (20,40,60,80):
        outline([(x-5,10),(x+5,10),(x+5,30),(x,35),(x-5,30)])
    click(w.rowTools[1,'Finish'])
    print('profile',w.item().Name,w.item().Shape.BoundBox)
    execute(w.rowTools[0,'Extrude'],depth)
    shape=w.item().Shape
    print(shape.BoundBox,shape.Volume,len(shape.Solids))
    assert len(shape.Solids)==1 and len(shape.Faces)==27
    assert abs(shape.Volume-16800)<.001
    assert abs(shape.BoundBox.XLength-100)<.001 and abs(shape.BoundBox.YLength-80)<.001
    v.view('iso')
    T.qWait(400)
    shot('Gable')
    w.d.saveAs(str(root/'Gable58.FCStd'))
    w.dirty=False
    print('PASS END')
