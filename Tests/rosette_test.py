"""Open the example, edit and dissolve a linked array using the inspector."""
from PySide6 import QtCore as C,QtTest,QtWidgets as W,QtGui as G
from pathlib import Path
import sketch_shapes as S,traceback
T=QtTest.QTest
Q=C.Qt

def run(w):
    try:
        root=Path(__file__).parent
        w.load(root/'Rosette23.FCStd',True)
        v=w.v
        v.view('iso')
        v.draw()
        T.qWait(350)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/'Rosette23.png'))
        s=w.d.Sketch
        w.pick(s.Name)
        w.editSketch()
        T.qWait(200)
        def edit(dissolve,idx=5):
            w.focusElement(idx)
            T.qWait(150)
            def enter():
                dlg=W.QApplication.activeModalWidget()
                if not dlg:return
                try:
                    box=dlg.findChild(W.QDialogButtonBox)
                    if dissolve:
                        btn=next(b for b in box.buttons() if box.buttonRole(b)==W.QDialogButtonBox.ActionRole)
                    else:
                        dlg.findChild(W.QSpinBox,'Count').setValue(7)
                        btn=box.button(W.QDialogButtonBox.Ok)
                    T.mouseClick(btn,Q.LeftButton)
                except Exception:
                    traceback.print_exc()
                    dlg.reject()
            C.QTimer.singleShot(400,enter)
            btn=next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()==w.t('Edit pattern/تعديل التكرار'))
            T.mouseClick(btn,Q.LeftButton)
        before=w.d.Body.Shape.Volume
        edit(False)
        assert s.GeometryCount==17 and w.d.Body.Shape.Volume>before
        i=next(i for i in S.copies(s) if S.pattern_for(s,i)['params']['kind']=='Circular')
        w.focusElement(i)
        print('PASS edited pattern from copy and updated solid')
        edit(True,i)
        assert len(S.groups(s))==1 and s.GeometryCount==17
        w.history(False)
        assert len(S.groups(s))==2
        print('PASS dissolve and undo')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
