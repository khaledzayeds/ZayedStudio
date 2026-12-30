"""Qt interaction with a synthetic three-part pedestal."""
import traceback
from pathlib import Path
from PySide6 import QtCore as C, QtWidgets as W, QtTest, QtGui as G
import model as M, body_ops as B, mate_ui, face_mate
T=QtTest.QTest
root=Path(__file__).parent
def run(w):
    try:
        w.new()
        def piece(kind,params,t):
            b=B.new(w.d)
            s=M.sketch(w.d,body=b)
            M.profile(s,kind,params)
            return M.solid(s,False,t)
        foot=piece('circle',(50,50,100),8)
        stem=piece('box',(18,28),75)
        cap=piece('circle',(50,50,78),5)
        w.changed(foot);w.v.view('iso');w.ribbon(6)
        def attach(base,moving,angle,edit=False):
            errors=[]
            def fill():
                dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
                try:
                    assert isinstance(dlg,mate_ui.Editor)
                    if not edit:
                        for combo,obj in zip(dlg.parts,[base,moving]):
                            combo.setCurrentIndex(combo.findData(obj.Name))
                    dlg.values[-1].setValue(angle)
                    T.qWait(160)
                    assert dlg.ok.isEnabled() and w.v.solidPreview,dlg.info.text()
                    T.mouseClick(dlg.ok,C.Qt.LeftButton)
                except Exception:
                    errors.append(traceback.format_exc())
                    if dlg:dlg.reject()
            C.QTimer.singleShot(240,fill)
            button=next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()=='Edit mate') if edit else w.buttons['Mate faces']
            T.mouseClick(button,C.Qt.LeftButton)
            assert not errors,errors
            assert face_mate.ours(w.item())
            return w.item()
        post=attach(foot,stem,30)
        top=attach(post,cap,0)
        assert len(w.v.scene)==3 and abs(top.Shape.BoundBox.ZMax-88)<1e-5
        w.pick(post.Name)
        attach(foot,stem,45,True)
        assert post.Twist==45
        M.resize(stem,-1,90)
        assert abs(top.Shape.BoundBox.ZMax-103)<1e-5
        w.changed(post);w.v.view('iso');T.qWait(350)
        im=w.grab();p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(root/'Pedestal28.png'))
        path=root/'Pedestal28.FCStd'
        w.d.saveAs(str(path))
        import Part
        step=str(root/'Pedestal28.step')
        from unittest.mock import patch
        with patch.object(w,'output',return_value=step):w.export('STEP')
        assert len(Part.read(step).Solids)==3
        w.dirty=False
        w.new();w.load(path,True)
        assert len(w.v.scene)==3 and abs(w.d.FaceMate001.Shape.BoundBox.ZMax-103)<1e-5
        print('PASS three linked parts, edit, resize, reopen, STEP')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
