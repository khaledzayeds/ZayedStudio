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
        def state():return [(o.Flat,H.settings(o),B.spec(o)) for o in seq],w.dirty,w.d.UndoCount
        initial=state()
        errors=[]
        def check():
            d=W.QApplication.activeModalWidget()
            try:
                assert d.ready and d.factors==[0,0,0]
                start=d.mesh[0][-1].copy()
                T.mouseClick(d.play,Q.LeftButton)
                T.qWait(700)
                T.mouseClick(d.play,Q.LeftButton)
                assert not d.playing and 0<d.master.value()<1000
                d.sequence.setCurrentIndex(1)
                d.master.setValue(500)
                assert d.factors==[1,.5,0],d.factors
                assert abs(d.mesh[0][-1]-start).max()>10
                d.rows[2][0].setValue(770)
                assert d.factors==[1,.5,.77]
                T.mouseClick(d.slots,Q.LeftButton)
                if d.slots.isChecked():d.slots.setChecked(False)
                assert not d.parts[-1].GetVisibility()
                d.slots.setChecked(True)
                d.sequence.setCurrentIndex(0)
                d.master.setValue(900)
                d.v.draw()
                T.qWait(200)
                im=d.grab()
                painter=G.QPainter(im)
                painter.drawPixmap(d.v.mapTo(d,C.QPoint(0,0)),d.screen().grabWindow(int(d.v.winId())))
                painter.end()
                assert im.save(str(root/'Fold-Study.png'))
                d.reset()
                assert (d.mesh[0][-1]==start).all()
                print('PASS playback and pause, ordered slider, individual control, paths, reset',flush=True)
            except Exception:errors.append(traceback.format_exc())
            finally:
                if d:d.reject()
        C.QTimer.singleShot(950,check)
        w.buttons['Fold study'].click()
        assert not errors,errors
        assert state()==initial
        w.buttons['Fold'].click()
        assert all(not o.Flat for o in seq)
        from flex_rig import posed_slots
        assert len(posed_slots(seq))==166
        w.buttons['Unfold'].click()
        assert all(o.Flat for o in seq)
        assert len(H.cuts(w.d.Pad))==83
        w.dirty=False
        w.pick('WoodBend001')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
