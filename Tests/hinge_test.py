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
        w.load(root/'Multi-Bend.FCStd',True)
        w.ribbon(4)
        seq=B.features(w.d)
        errors=[]
        def editor(config,cancel):
            dlg=W.QApplication.activeModalWidget()
            try:
                dlg.styleBox.setCurrentIndex(H.PATTERNS.index(config[0]))
                assert dlg.strip.lines
                before=dlg.strip.lines
                dlg.fields[0].setValue(.1)
                assert not dlg.apply.isEnabled() and not dlg.strip.lines
                for spin,x in zip(dlg.fields,config[1:]):spin.setValue(x)
                T.qWait(140)
                assert dlg.apply.isEnabled() and before!=dlg.strip.lines
                assert dlg.strip.lines==H.generate(dlg.strip.zone,config)
                if config[0]=='Serpentine':assert dlg.grab().save(str(root/'Hinge-Editor.png'))
                T.mouseClick(dlg.cancel if cancel else dlg.apply,Q.LeftButton)
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        def set_style(i,config,cancel=False):
            o=seq[i]
            prev=H.settings(o)
            T.mouseClick(w.tree.viewport(),Q.LeftButton,Q.NoModifier,w.tree.visualItemRect(w.nodes[o.Name]).center())
            assert w.item()==o
            C.QTimer.singleShot(240,lambda:editor(config,cancel))
            w.buttons['Living Hinges'].click()
            assert not errors,errors
            assert H.settings(o)==(prev if cancel else config)
        set_style(0,('Straight',3.,20.,2.,2.))
        set_style(1,('Serpentine',2.5,18.,1.8,1.))
        set_style(2,('Hex',4.,16.,2.2,1.5))
        set_style(0,('Morse',2.7,18.,2.,1.),True)
        print('PASS tree selections, independent editing, invalid pitch, preview, cancel',flush=True)
        w.buttons['Unfold'].click()
        assert len(H.cuts(w.d.Pad))==83
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            old=w.output
            w.output=lambda ext:str(Path(tmp)/('test.'+ext))
            try:w.buttons['DXF'].click()
            finally:w.output=old
            assert (Path(tmp)/'test.dxf').read_bytes()==(root/'Living-Hinges.dxf').read_bytes()
        print('PASS DXF via ribbon matches measured paths',flush=True)
        w.dirty=False
        w.load(root/'Living-Hinges.FCStd',True)
        w.ribbon(4)
        w.pick('WoodBend001')
        v.view('top')
        T.qWait(200)
        shot('Living-Hinges')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
