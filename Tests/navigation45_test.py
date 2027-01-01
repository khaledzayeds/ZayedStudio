"""Qt mouse gestures on an empty part, active sketch and solid."""
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W, QtTest
Q=C.Qt
T=QtTest.QTest

def run(w):
    w.new()
    v=w.v
    cam=v.cam
    T.qWait(200)
    center=v.rect().center()
    def drag(button,mods=Q.NoModifier,offset=C.QPoint(70,45)):
        T.mousePress(v,button,mods,center-offset)
        T.mouseMove(v,center+offset,20)
        T.mouseRelease(v,button,mods,center+offset)
    def pose():return cam.GetPosition(),cam.GetFocalPoint(),cam.GetViewUp()
    original=pose()
    drag(Q.LeftButton)
    assert original==pose()
    drag(Q.MiddleButton)
    assert original[0]!=pose()[0] and original[1]==pose()[1]
    for button,mods in ((Q.MiddleButton,Q.ShiftModifier),(Q.RightButton,Q.NoModifier)):
        before=pose()
        drag(button,mods)
        assert before[1]!=pose()[1] and before[2]==pose()[2]
    scale=cam.GetParallelScale()
    e=G.QWheelEvent(C.QPointF(center),C.QPointF(center),C.QPoint(),C.QPoint(0,120),Q.NoButton,Q.NoModifier,Q.ScrollUpdate,False)
    W.QApplication.sendEvent(v,e)
    assert cam.GetParallelScale()<scale
    v.view('top')
    w.buttons['Rectangle'].click()
    drag(Q.LeftButton)
    w.solid(False,10)
    pad=w.item()
    before=pad.Shape.Volume
    v.view('top')
    pos=pose()
    drag(Q.LeftButton)
    assert pose()==pos
    T.mouseClick(v,Q.LeftButton,pos=center)
    assert w.face and w.face[0]==pad.Name,w.face
    w.buttons['Circle'].click()
    drag(Q.LeftButton,offset=C.QPoint(9,9))
    w.solid(True,15)
    assert 0<w.item().Shape.Volume<before
    w.dirty=False
    print('PASS END')
