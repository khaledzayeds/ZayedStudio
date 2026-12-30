"""Viewport picks through the desktop, including model edges and a face perimeter."""
from PySide6 import QtCore as C,QtTest,QtGui as G
from pathlib import Path
import traceback
import FreeCAD as A,Part
import model as M
T=QtTest.QTest
root=Path(__file__).parent

def run(w):
    v=w.v
    def fresh():
        w.dirty=False
        w.new()
    def shot(name):
        T.qWait(180)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/(name+'.png')))
    def pick(point):
        x,y=v.notes.project(point)
        k=v.devicePixelRatioF()
        pos=C.QPoint(round(x/k),round((v.GetRenderWindow().GetSize()[1]-1-y)/k))
        T.mouseClick(v,C.Qt.LeftButton,pos=pos)
        T.qWait(110)
    def command(tab,key,configure):
        errors=[]
        w.ribbon(tab)
        def enter():
            dlg=getattr(w,'edgeEditor',None)
            try:
                assert dlg and dlg.ready
                configure(dlg)
                assert dlg.apply.isEnabled(),dlg.info.text()
                T.mouseClick(dlg.apply,C.Qt.LeftButton)
                assert not dlg.isVisible()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(420,enter)
        T.mouseClick(w.buttons[key],C.Qt.LeftButton)
        assert not errors,errors
        print('PASS',key,flush=True)
        return w.item()
    def drag(dlg,field):
        x,y,a,b,_=next(entry for entry in dlg.arrowHits if entry[-1]==field)
        scale=v.devicePixelRatioF()
        start=C.QPoint(round(x/scale),round((v.GetRenderWindow().GetSize()[1]-1-y)/scale))
        end=start+C.QPoint(round(8*a/(a*a+b*b)/scale),round(-8*b/(a*a+b*b)/scale))
        initial=field.value()
        T.mousePress(v,C.Qt.LeftButton,pos=start)
        T.mouseMove(v,end,40)
        T.mouseRelease(v,C.Qt.LeftButton,pos=end)
        T.qWait(220)
        assert abs(field.value()-initial-8)<1,(field.value(),initial)
    try:
        fresh()
        boxes=[]
        for x in [0,80]:
            o=w.d.addObject('Part::Feature','Block')
            o.Shape=Part.makeBox(50,40,12,A.Vector(x,0,0))
            boxes.append(o)
        w.changed(boxes[0])
        def mate(dlg):
            v.view('top')
            x,y=v.notes.project((25,20,12))
            scale=v.devicePixelRatioF()
            hover=C.QPoint(round(x/scale),round((v.GetRenderWindow().GetSize()[1]-1-y)/scale))
            T.mouseMove(v,hover,40)
            T.qWait(250)
            assert dlg.hoverKey==(boxes[0].Name,'Face6'),dlg.hoverKey
            pick((25,20,12))
            pick((105,20,12))
            assert dlg.args()[1][1]=='Face6',dlg.args()
            v.view('iso')
            drag(dlg,dlg.values[-2])
            dlg.values[-2].setValue(8)
            dlg.values[-1].setValue(25)
            shot('Mate38')
        out=command(6,'Mate faces',mate)
        assert out.Gap==8 and out.Twist==25
        fresh()
        s=M.sketch(w.d)
        M.profile(s,'box',(80,45))
        w.changed(M.solid(s,False,22))
        def rim(dlg):
            v.view('top')
            pick((40,20,22))
        cap=command(3,'Planar face',rim)
        assert abs(cap.Shape.Area-3600)<1e-5
        cap.Visibility=False
        def edges(dlg):
            v.view('top')
            pick((40,.15,22))
            pick((40,44.85,22))
            assert dlg.apply.isEnabled(),dlg.info.text()
        out=command(3,'Ruled surface',edges)
        assert abs(out.Shape.Area-3600)<1e-4
        fresh()
        def draw(z):
            def clicks(dlg):
                v.view('top')
                dlg.offset.setValue(z)
                for point in [(0,0,z),(45,30+z/3,z),(90,0,z)]:pick(point)
                assert len(dlg.points)==3,dlg.points
                if z:
                    dlg.frameView('iso')
                    drag(dlg,dlg.fields[2])
                    assert abs(dlg.points[-1].z-z-8)<1
                    shot('Curve38')
            return clicks
        a=command(2,'Spline 3D',draw(0))
        b=command(2,'Bezier',draw(55))
        def loft(dlg):
            v.view('front')
            for o in (a,b):
                e=o.Shape.Edges[0]
                pick(tuple(e.valueAt((e.FirstParameter+e.LastParameter)/2)))
            v.view('iso')
            assert dlg.apply.isEnabled(),dlg.info.text()
            shot('Surface38')
        out=command(3,'Surface loft',loft)
        assert list(out.Sources)==[a,b] and out.Shape.Area>100
        w.d.saveAs(str(root/'Surface38.FCStd'))
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
