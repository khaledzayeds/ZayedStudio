"""Construct the editable orchid through desktop commands and verify persistence."""
from PySide6 import QtWidgets as W, QtCore as C,QtTest,QtGui as G
from pathlib import Path
import traceback
import FreeCAD as A,Part
from orchid_data import patches,stem,core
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
    def command(tab,key,configure):
        errors=[]
        w.ribbon(tab)
        T.qWait(120)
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
        assert w.buttons[key].isVisible(),key
        T.mouseClick(w.buttons[key],C.Qt.LeftButton)
        assert not errors,errors
        print('PASS',key,flush=True)
        return w.item()
    fresh()
    def path(pts,kind,diameter):
        def draw(dlg):
            add=next(b for b in dlg.findChildren(W.QPushButton) if 'Add XYZ' in b.text())
            for p in pts:
                dlg.number.setCurrentIndex(len(dlg.points))
                for f,n in zip(dlg.fields,p):f.setValue(n)
                T.mouseClick(add,C.Qt.LeftButton)
            dlg.frameView('fit')
            T.qWait(200)
        curve=command(2,kind,draw)
        def sweep(dlg):
            assert dlg.options[dlg.rows[0].currentIndex()-1]==curve
            dlg.diameter.setValue(diameter)
            dlg.preview()
            dlg.frameView('iso')
            if kind=='Spline 3D':shot('Stem40')
        return command(0,'Round sweep',sweep)
    stalk=path(stem,'Spline 3D',4)
    hub=path(core,'Polyline 3D',14)
    for angle,t,rows in patches:
        def patch(dlg):
            dlg.angle.setValue(angle)
            dlg.depth.setValue(t)
            dlg.data.setPlainText(rows)
            use=next(b for b in dlg.findChildren(W.QPushButton) if 'Use XYZ' in b.text())
            T.mouseClick(use,C.Qt.LeftButton)
            assert len(dlg.points)==15
            if angle==14:
                dlg.toggle(7)
                dlg.frameView('iso')
                shot('Guides40')
        part=command(3,'Guided patch',patch)
        assert part.Degrees==angle and len(part.Shape.Solids)==1 and part.Shape.isValid()
    assert len(w.visible_objects(w.d))==8
    v.view('top')
    v.view('fit')
    shot('OrchidTop40')
    v.view('iso')
    v.view('fit')
    shot('Orchid40')
    file=root/'Orchid40.FCStd'
    w.d.saveAs(str(file))
    fresh()
    w.load(file,True)
    parts=w.visible_objects(w.d)
    assert len(parts)==8 and all(o.Shape.isValid() and len(o.Shape.Solids)==1 for o in parts)
    print('PASS END orchid',sum(o.Shape.Volume for o in parts),flush=True)
    w.testing=False
