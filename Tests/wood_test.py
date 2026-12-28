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
    try:
        import model as M, wood
        w.new()
        T.qWait(160)
        s=M.sketch(w.d)
        M.profile(s,'box',(200,120))
        w.changed(s)
        w.ribbon(0)
        w.buttons['Wood Base'].click()
        w.inputs['Material'].setCurrentIndex(2)
        w.inputs['Kerf'].setValue(.2)
        w.boardApply.click()
        p=w.d.Pad
        assert p.BoardMaterial=='Oak' and p.Length.Value==3
        print('PASS board from profile')
        h=M.sketch(w.d,face=M.topface(p))
        M.profile(h,'circle',(60,40,22))
        cut=M.solid(h,True,8,False,True)
        w.changed(cut)
        w.tree.scrollToItem(w.nodes[p.Name])
        T.mouseClick(w.tree.viewport(),Q.LeftButton,Q.NoModifier,w.tree.visualItemRect(w.nodes[p.Name]).center())
        w.inputs['Material'].setCurrentIndex(1)
        w.inputs['Thickness'].setValue(4)
        w.inputs['Grain'].setValue(35)
        w.boardApply.click()
        assert abs(cut.Shape.Volume-4*(24000-121*math.pi))<.001
        assert wood.base(cut)==p and p.GrainAngle==35
        print('PASS tree edit and through cut')
        path=root/'Wood-Preview.FCStd'
        w.d.saveAs(str(path))
        w.dirty=False
        w.new()
        s=M.sketch(w.d)
        M.profile(s,'box',(160,100))
        w.changed(s)
        w.solid(False,6)
        w.chooseFace('Pad',(80,50,6))
        w.ribbon(4)
        w.buttons['Wood Base'].click()
        assert w.inputs['Thickness'].value()==6
        w.boardApply.click()
        assert wood.tagged(w.d.Pad) and len(M.features(w.d.Body))==1
        print('PASS convert existing pad from face')
        w.dirty=False
        w.load(path,True)
        w.pick('Pad')
        assert w.inputs['Grain'].value()==35 and w.inputs['Material'].currentData()=='Birch plywood'
        v.view('iso')
        w.ribbon(4)
        shot('Wood-Preview')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
