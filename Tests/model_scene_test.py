"""Additional solids, profile/path selection, moving a linked section and cancel."""
import math,traceback
import FreeCAD as A
from PySide6 import QtCore as C,QtTest
import model as M,zayed_forms as F

T=QtTest.QTest

def run(w):
    v=w.v
    def fresh():
        w.dirty=False
        w.new()
    def circle(z,x=0):
        s=M.sketch(w.d)
        M.profile(s,'circle',(x,0,20))
        F.move(s,A.Vector(0,0,z))
        w.changed(s)
        return s
    def edit(tab,key,setup,cancel=False):
        errors=[]
        w.ribbon(tab)
        def enter():
            dlg=w.edgeEditor
            try:
                setup(dlg)
                T.qWait(330)
                assert dlg.apply.isEnabled(),dlg.info.text()
                T.mouseClick(dlg.cancel if cancel else dlg.apply,C.Qt.LeftButton)
                assert not dlg.isVisible()
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(400,enter)
        T.mouseClick(w.buttons[key],C.Qt.LeftButton)
        assert not errors,errors
        print('PASS',key,'cancel' if cancel else 'apply')
        return w.item()
    def pick(p):
        x,y=v.notes.project(p)
        k=v.devicePixelRatioF()
        T.mouseClick(v,C.Qt.LeftButton,pos=C.QPoint(round(x/k),round((v.GetRenderWindow().GetSize()[1]-1-y)/k)))
        T.qWait(150)
    try:
        fresh()
        a=circle(0)
        b=circle(50)
        def sections(dlg):
            dlg.frameView('front')
            pick((4,0,0))
            pick((4,0,50))
        loft=edit(0,'Loft',sections)
        assert abs(loft.Shape.Volume-5000*math.pi)<.001
        def shift(dlg):
            dlg.frameView('front')
            pick((5,0,50))
            assert dlg.section==b
            dlg.fields[2].setValue(70)
            T.qWait(300)
            assert len(dlg.overlays)>=3 and b.Placement.Base.z==50
        v.view('right')
        old=v.cam.GetPosition()
        edit(0,'Move section',shift,True)
        assert b.Placement.Base.z==50 and v.cam.GetPosition()==old
        edit(0,'Move section',shift)
        assert abs(loft.Shape.Volume-7000*math.pi)<.001
        for tab,key in [(3,'Surface sweep'),(0,'Sweep')]:
            fresh()
            s=circle(0)
            path=F.change(w.d,'Polyline 3D',points=[A.Vector(),A.Vector(0,0,60)])
            w.changed(path)
            def sweep(dlg):
                dlg.frameView('front')
                pick((5,0,0))
                pick((0,0,35))
            result=edit(tab,key,sweep)
            assert list(result.Sources)==[s,path] and result.Shape.Area>0
        fresh()
        s=circle(0,40)
        def spin(dlg):
            dlg.frameView('top')
            pick((50,0,0))
            dlg.angle.setValue(180)
        result=edit(0,'Revolve',spin)
        assert abs(result.Shape.Volume-4000*math.pi**2)<.001
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
