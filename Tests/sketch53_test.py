"""Selection-first relations and label layout with actual Qt clicks."""
from pathlib import Path
import FreeCAD as A,Part,model as M,sketch_snap
from PySide6 import QtCore as C,QtGui as G,QtTest
V=A.Vector
T=QtTest.QTest
Q=C.Qt

def run(w):
    w.dirty=False
    w.new()
    s=M.sketch(w.d)
    M.profile(s,'box',(100,60))
    for y,h in [(80,82),(105,111)]:
        s.addGeometry(Part.LineSegment(V(10,y,0),V(90,h,0)))
    for x in (22,72):s.addGeometry(Part.Circle(V(x,30,0),V(0,0,1),10))
    w.changed(s)
    w.editSketch()
    v=w.v
    n=v.notes
    T.qWait(300)
    def hit(p,ctrl=False):
        x,y=n.project(tuple(p))
        pos=C.QPoint(round(x),round(v.height()-1-y))
        T.mouseClick(v,Q.LeftButton,Q.ControlModifier if ctrl else Q.NoModifier,pos)
        T.qWait(130)
    def line(i,ctrl=False):
        g=s.Geometry[i]
        hit((g.StartPoint+g.EndPoint)*.5,ctrl)
    def shot(title):
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(Path(__file__).with_name(title+'53.png')))
    assert n.free=={4,5,6,7},n.free
    assert len([i for i,*_ in n.labels if 0<=i<4])==2,n.labels
    for _,x,y,h in n.labels:
        assert not any(abs(x-u)<h+11 and abs(y-t)<23 for _,u,t in n.badges)
    line(4)
    assert 'Horizontal' in w.quickRelations
    line(5,True)
    assert set(w.quickRelations)=={'Equal','Parallel','Perpendicular'},w.quickRelations
    shot('Relations')
    before=s.DoF
    T.mouseClick(w.quickRelations['Parallel'],Q.LeftButton)
    T.qWait(230)
    assert s.DoF==before-1 and s.Constraints[-1].Type=='Parallel'
    idx=len(s.Constraints)-1
    _,x,y=next(a for a in n.badges if a[0]==idx)
    T.mouseClick(v,Q.LeftButton,pos=C.QPoint(round(x),round(v.height()-1-y)))
    assert n.selection==('Constraint',idx),n.selection
    T.keyClick(v,Q.Key_Delete)
    assert s.DoF==before
    hit(V(22,40,0))
    hit(V(72,40,0),True)
    assert set(w.quickRelations)=={'Equal','Concentric','Tangent'},w.quickRelations
    T.mouseClick(w.quickRelations['Equal'],Q.LeftButton)
    T.qWait(250)
    assert s.Constraints[-1].Type=='Equal'
    assert len([q for q,label in sketch_snap.candidates([s.Geometry[6]],None) if label.startswith('Quadrant')])==4
    w.pencil.start('Line')
    x,y=n.project((22,68,0))
    pt,label=w.pencil.snapped(C.QPointF(x,v.height()-1-y))
    assert pt[0]==22 and w.pencil.guides,(pt,label)
    w.pencil.stop()
    w.dirty=False
    print('PASS END')
