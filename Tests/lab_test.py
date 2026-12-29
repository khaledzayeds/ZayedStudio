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
        import model as M, wood, wood_bend as B
        import living_hinge as H
        w.load(root/'Living-Hinges.FCStd',True)
        w.ribbon(4)
        w.pick('WoodBend001')
        seq=B.features(w.d)
        settings=[H.settings(o) for o in seq]
        errors=[]
        import tempfile
        def compare():
            dlg=W.QApplication.activeModalWidget()
            try:
                assert len(dlg.selected())==6
                T.qWait(160)
                assert dlg.grab().save(str(root/'Hinge-Lab.png'))
                with tempfile.TemporaryDirectory() as folder:
                    output=Path(folder)/'lab.dxf'
                    dlg.filename=lambda:str(output)
                    T.mouseClick(dlg.export,Q.LeftButton)
                    assert output.read_bytes()==(root/'Hinge-Samples.dxf').read_bytes()
                    dlg.cards[2][0].setChecked(False)
                    assert len(dlg.selected())==5
                    T.mouseClick(dlg.export,Q.LeftButton)
                    assert b'HINGE_03' not in output.read_bytes()
                    dlg.cards[2][0].setChecked(True)
                    dlg.mode.setCurrentIndex(1)
                    assert len(dlg.selected())==6
                    T.mouseClick(dlg.export,Q.LeftButton)
                    assert output.read_bytes()==(root/'Pitch-Samples.dxf').read_bytes()
                print('PASS selected exports, pitch variation and style DXF',flush=True)
                dlg.fields[0].setValue(80)
                assert not dlg.export.isEnabled() and not dlg.cards[0][-1].isEnabled()
                dlg.fields[0].setValue(2.5)
                T.mouseClick(dlg.cards[3][-1],Q.LeftButton)
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(450,compare)
        w.buttons['Hinge lab'].click()
        assert not errors,errors
        assert H.settings(seq[1])[1]==2.75
        assert settings[0]==H.settings(seq[0]) and settings[2]==H.settings(seq[2])
        w.history(False)
        assert [H.settings(o) for o in seq]==settings
        print('PASS invalid exclusion, use sample on selected bend, undo',flush=True)
        w.dirty=False
        w.caption()
        w.pick('WoodBend001')
        w.ribbon(4)
        v.view('top')
        shot('Hinge-Studio')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
