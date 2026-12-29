"""Qt mouse test using native dialog controls with the file chooser supplied by the test."""
import FreeCAD as A, artwork as Art, model as M, foundation as F, sketch_ops as X
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
from pathlib import Path
from unittest.mock import patch
import json,traceback
T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent
def run(w):
    v=w.v
    def shot(name,dlg=None):
        v.draw();T.qWait(300)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        if dlg:p.drawPixmap(w.mapFromGlobal(dlg.mapToGlobal(C.QPoint(0,0))),dlg.grab())
        p.end()
        assert im.save(str(root/name))
    try:
        for file in ('Check24.dxf','Star24.svg'):
            w.dirty=False
            w.new()
            s=M.sketch(w.d)
            F.append(s,'Rectangle',(-90,-55),(90,55));X.check(s)
            pad=M.solid(s,False,6)
            w.changed(pad)
            v.view('top')
            T.qWait(250)
            x,y=v.notes.project((0,0,6))
            T.mouseClick(v,Q.LeftButton,Q.NoModifier,C.QPoint(round(x),round(v.height()-1-y)))
            assert w.face
            errors=[]
            def enter():
                dlg=W.QApplication.activeModalWidget()
                if isinstance(dlg,W.QProgressDialog):
                    C.QTimer.singleShot(250,enter)
                    return
                try:
                    assert dlg and dlg.objectName()=='Artwork'
                    table=dlg.findChild(W.QTableWidget)
                    combo=table.cellWidget(0,1)
                    combo.setCurrentIndex(combo.findData('Cut'))
                    for key,val in [('width',100 if file.endswith('svg') else 45),('x',8),('y',5),('angle',8),('depth',.6),('stroke',1.2)]:
                        dlg.findChild(W.QDoubleSpinBox,key).setValue(val)
                    if file.endswith('svg'):shot('Artwork24.png',dlg)
                    T.mouseClick(dlg.findChild(W.QPushButton,'Preview'),Q.LeftButton)
                    assert v.solidPreview,[l.text() for l in dlg.findChildren(W.QLabel)]
                    if file.endswith('svg'):shot('Artwork-preview24.png',dlg)
                    print('PASS preview',file)
                    T.mouseClick(dlg.findChild(W.QPushButton,'Apply'),Q.LeftButton)
                    assert not dlg.isVisible(),[l.text() for l in dlg.findChildren(W.QLabel)]
                except Exception:
                    errors.append(traceback.format_exc())
                    if dlg:dlg.reject()
            with patch.object(W.QFileDialog,'getOpenFileName',return_value=(str(root/file),'')):
                C.QTimer.singleShot(500,enter)
                T.mouseClick(w.buttons['Artwork'],Q.LeftButton)
            assert not errors,errors
            o=w.item()
            assert Art.ours(o) and o.Shape.Volume<pad.Shape.Volume and not pad.Visibility
            assert abs(json.loads(o.Design)['x']-8)<1e-6
            print('PASS apply',file,o.Shape.Volume)
        v.view('iso')
        shot('Star24.png')
        w.d.saveAs(str(root/'Star24.FCStd'))
        Art.export_face(o,root/'Star24.dxf')
        def reposition():
            dlg=W.QApplication.activeModalWidget()
            if not dlg:return
            dlg.findChild(W.QDoubleSpinBox,'x').setValue(-7)
            T.mouseClick(dlg.findChild(W.QPushButton,'Apply'),Q.LeftButton)
            if dlg.isVisible():dlg.reject()
        C.QTimer.singleShot(400,reposition)
        edit=next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()==w.t('Edit artwork/تعديل الزخرفة'))
        T.mouseClick(edit,Q.LeftButton)
        assert json.loads(o.Design)['x']==-7
        w.history(False)
        assert json.loads(o.Design)['x']==8
        print('PASS edit artwork, undo position')
        w.history(False)
        assert pad.Visibility and not w.d.getObject('Artwork')
        print('PASS undo')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
