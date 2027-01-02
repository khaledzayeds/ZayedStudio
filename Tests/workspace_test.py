"""Command shell, bilingual layout and sketch parameter changes."""
from PySide6 import QtCore as C,QtGui as G,QtTest,QtWidgets as W
from pathlib import Path
import traceback
T=QtTest.QTest
Q=C.Qt
def run(w):
    v=w.v
    def shot(name):
        T.qWait(300)
        v.draw();T.qWait(300)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(Path(__file__).parent/(name+'.png')))
        print(name,w.size(),v.size(),w.actions.sizeHint(),w.strip.horizontalScrollBar().maximum())
    try:
        if w.ar:w.language()
        w.load(Path(__file__).parent/'Star24.FCStd',True)
        w.pick('Pad')
        shot('Workspace24')
        assert not w.inspector.horizontalScrollBar().maximum()
        face=dict(v.notes.cube)['top']
        scale=v.xy(C.QPointF(1,0))[0]
        x,y=[(a+b)/2 for a,b in zip(face[0],face[2])]
        T.mouseClick(v,Q.LeftButton,pos=C.QPoint(round(x/scale),round((v.GetRenderWindow().GetSize()[1]-1-y)/scale)))
        assert v.cam.GetDirectionOfProjection()[2]<-.999
        v.view('iso')
        print('PASS cube tap')
        w.search.setText('Extrude')
        assert not w.nodes['Pad'].isHidden() and w.nodes['Sketch'].isHidden()
        w.search.clear()
        assert not w.nodes['Sketch'].isHidden()
        for i,b in enumerate(w.spaces):
            T.mouseClick(b,Q.LeftButton)
            assert w.tab==[0,6,21,26,5][i] and not w.strip.horizontalScrollBar().maximum()
        w.pick('Sketch')
        w.editSketch()
        shot('WorkspaceSketch24')
        for spin in w.inputs.values():
            assert spin.lineEdit().width()>80 and spin.lineEdit().text().endswith(' mm')
        assert not w.inspector.horizontalScrollBar().maximum()
        assert 'Rectangle' in w.buttons
        w.inputs[8].setValue(210)
        w.inputs[9].setValue(130)
        btn=next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()=='Apply')
        T.mouseClick(btn,Q.LeftButton)
        assert abs(w.d.Pad.Shape.Volume-210*130*6)<.001
        w.history(False)
        assert abs(w.d.Pad.Shape.Volume-180*110*6)<.001
        print('PASS grouped dimension edit, undo and search')
        w.language()
        w.pick('Artwork')
        w.ribbon(4)
        v.view('iso')
        shot('WorkspaceArabic24')
        assert w.ar and w.tools.layoutDirection()==Q.RightToLeft
        assert w.tools.mapTo(w,C.QPoint()).x()<w.v.mapTo(w,C.QPoint()).x()
        w.panels();assert w.tools.isHidden()
        w.panels();assert not w.tools.isHidden()
        print('PASS bilingual tabs and panels')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
