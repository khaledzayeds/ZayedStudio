"""Workspace navigation, visual plane selection and command inventory."""
from pathlib import Path
from PySide6 import QtCore as C,QtTest,QtGui as G
import studio_catalog as catalog
Q=C.Qt
T=QtTest.QTest

def run(w):
    w.new()
    T.qWait(150)
    def click(b,pos=None):
        assert b.isVisible() and b.isEnabled(),b
        T.mouseClick(b,Q.LeftButton,pos=pos or b.rect().center())
        T.qWait(140)
    def shot(name):
        T.qWait(250)
        im=w.grab()
        if w.v.isVisible():
            p=G.QPainter(im)
            p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
            p.end()
        assert im.save(str(Path(__file__).with_name(name+'51.png')))
    click(w.spaces[0])
    for key in ['XZ','YZ','XY']:
        click(w.rowTools[1,'Sketch'])
        assert w.picker.isVisible() and w.pages.currentWidget()==w.picker.panel
        pos=w.picker.labels[key].center().toPoint()
        T.mouseMove(w.picker,pos)
        T.qWait(120)
        if key=='XY':shot('Design')
        click(w.picker,pos)
        assert w.plane==key and w.v.isVisible()
        assert abs(w.v.cam.GetDirectionOfProjection()[{'XY':2,'XZ':1,'YZ':0}[key]])>.999
    click(w.rowTools[1,'Sketch'])
    T.keyClick(w.picker,Q.Key_Escape)
    assert w.v.isVisible()
    d=w.d
    click(w.send[0])
    assert w.tab==6 and w.d==d
    counts=[0,0]
    for n,(_,ids) in enumerate(catalog.SPACES):
        click(w.spaces[n])
        assert w.tab==(0 if n==0 else ids[0])
        if n==2:shot('Slicing')
        for (page,key),button in w.rowTools.items():
            assert button.isVisible() and not button.icon().isNull(),(page,key)
            counts[0]+=1
        assert not w.strip.horizontalScrollBar().maximum()
    w.upcoming.click()
    assert w.roadmap.isVisible()
    for group in w.roadmap.menu().actions():
        for action in group.menu().actions():
            assert not action.isEnabled()
            counts[1]+=1
    assert counts[1]>0 and not d.Objects
    w.upcoming.click()
    w.language()
    T.qWait(250)
    click(w.spaces[0])
    click(w.rowTools[1,'Sketch'])
    shot('Arabic')
    w.language()
    print('PASS END',counts,w.width(),w.v.size(),flush=True)
