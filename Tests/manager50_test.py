"""Draw and machine a part using the Classic command manager."""
from PySide6 import QtTest,QtCore as C
from PySide6 import QtGui as G
from pathlib import Path
from math import pi
import traceback
Q=C.Qt
T=QtTest.QTest
def run(w):
    w.new()
    w.ribbon(0)
    v=w.v
    def click(widget,pos=None):
        T.qWait(100)
        assert widget.isVisible() and widget.isEnabled()
        T.mouseClick(widget,Q.LeftButton,pos=pos or widget.rect().center())
        T.qWait(120)
    def viewport():
        return C.QRect(v.mapTo(w,C.QPoint()),v.size())
    def check(page):
        T.qWait(150)
        assert w.pages.currentWidget()==page and page.isVisible()
        assert w.strip.isVisible() and w.tabRow.isVisible() and w.head.parentWidget().isVisible()
        assert w.split.count()==2 and w.tools.mapTo(w,C.QPoint()).x()<viewport().left()
        assert viewport()==base,(base,viewport())
        assert w.propertyTab.isChecked()==(page!=w.outline)
    def shot(name):
        im=w.grab()
        painter=G.QPainter(im)
        painter.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        painter.end()
        assert im.save(str(Path(__file__).with_name(name+'50.png')))
    def draw(tool,start,end,z=0):
        click(w.buttons[tool])
        a,b=[point(*p,z) for p in (start,end)]
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,b,30)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
        T.qWait(220)
        assert w.editing()
        check(w.inspector)
        click(w.buttons['Finish'])
        assert w.tab==0
        check(w.outline)
    def point(x,y,z):
        a,b=v.notes.project((x,y,z))
        p=C.QPoint(round(a),round(v.height()-1-b))
        assert v.rect().contains(p),p
        return p
    def depth(key,cancel=False):
        eye=v.cam.GetPosition();scale=v.cam.GetParallelScale()
        errors=[]
        def accept():
            d=w.edgeEditor
            try:
                if key=='Cut':d.all.setChecked(True)
                else:d.length.setValue(10)
                T.qWait(370)
                assert d.ok.isEnabled(),d.info.text()
                check(w.commandPage)
                assert w.commandPage.widget()==d and v.solidPreview
                assert not w.strip.isEnabled()
                shot(key)
                d.length.setValue(12 if cancel else 10)
                click(w.featureTab)
                check(w.outline)
                assert v.solidPreview
                if cancel:
                    T.keyClick(w.tree,Q.Key_Escape)
                    T.qWait(160)
                    # The nested command loop unwinds after this callback returns.
                    def watchdog():
                        if w.edgeEditor is d:
                            errors.append('Esc did not cancel')
                            d.reject()
                    C.QTimer.singleShot(500,watchdog)
                else:
                    click(w.propertyTab)
                    check(w.commandPage)
                    assert d.length.value()==10
                    click(d.ok)
            except Exception:
                errors.append(traceback.format_exc())
                if d:d.reject()
        C.QTimer.singleShot(550,accept)
        click(w.buttons[key])
        assert not errors,errors
        check(w.outline)
        assert not w.edgeEditor and not v.solidPreview and w.strip.isEnabled()
        assert v.cam.GetPosition()==eye and abs(v.cam.GetParallelScale()-scale)<1e-6
    T.qWait(240)
    base=viewport()
    check(w.outline)
    print('base',base,flush=True)
    click(w.tree.viewport(),w.tree.visualItemRect(w.references['XY']).center())
    draw('Rectangle',(0,0),(100,60))
    depth('Extrude',True)
    assert not w.d.getObject('Pad')
    depth('Extrude')
    assert abs(w.d.Body.Shape.Volume-60000)<.01
    v.view('top')
    click(v,point(50,30,10))
    assert w.face and w.tab==1
    draw('Circle',(50,30),(55,30),10)
    depth('Cut')
    assert abs(w.d.Body.Shape.Volume-(60000-250*pi))<.01
    click(w.propertyTab)
    check(w.inspector)
    click(w.featureTab)
    check(w.outline)
    shot('Tree')
    w.language()
    check(w.outline)
    click(w.propertyTab)
    check(w.inspector)
    w.language()
    w.dirty=False
    print('PASS END')
