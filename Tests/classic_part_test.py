"""Draw and machine a part using the Classic command manager."""
from PySide6 import QtTest,QtCore as C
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
    def draw(tool,start,end,z=0):
        click(w.buttons[tool])
        a,b=[point(*p,z) for p in (start,end)]
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,b,30)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
        T.qWait(220)
        assert w.editing()
        click(w.buttons['Finish'])
        assert w.tab==0
    def point(x,y,z):
        a,b=v.notes.project((x,y,z))
        p=C.QPoint(round(a),round(v.height()-1-b))
        assert v.rect().contains(p),p
        return p
    def depth(key):
        errors=[]
        def accept():
            d=w.edgeEditor
            try:
                if key=='Cut':d.all.setChecked(True)
                else:d.length.setValue(10)
                T.qWait(370)
                assert d.ok.isEnabled(),d.info.text()
                click(d.ok)
            except Exception:
                errors.append(traceback.format_exc())
                if d:d.reject()
        C.QTimer.singleShot(550,accept)
        click(w.buttons[key])
        assert not errors,errors
    T.qWait(240)
    click(w.tree.viewport(),w.tree.visualItemRect(w.references['XY']).center())
    draw('Rectangle',(0,0),(100,60))
    depth('Extrude')
    assert abs(w.d.Body.Shape.Volume-60000)<.01
    v.view('top')
    click(v,point(50,30,10))
    assert w.face and w.tab==1
    draw('Circle',(50,30),(55,30),10)
    depth('Cut')
    assert abs(w.d.Body.Shape.Volume-(60000-250*pi))<.01
    w.dirty=False
    print('PASS END')
