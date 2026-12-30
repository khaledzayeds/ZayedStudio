"""Qt integration. Optional external fixture never needs to be committed."""
import os,traceback,math,time
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets as W,QtCore as C,QtGui as G,QtTest
import model as M,vector_ui as UI,vector_sketch as V

T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent
def run(w):
    v=w.v
    source=os.environ.get('ZAYED_TEST_SVG')
    path=source or str(root/'Star24.svg')
    def shot(name,dlg=None):
        T.qWait(150)
        if dlg:im=dlg.grab()
        else:
            v.draw();T.qWait(250)
            im=w.grab()
            p=G.QPainter(im)
            p.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
            p.end()
        assert im.save(str(root/(name+'26.png')))
    def action(key,handler):
        errors=[]
        started=time.perf_counter()
        def press():
            dlg=W.QApplication.activeModalWidget() or getattr(w,'edgeEditor',None)
            if isinstance(dlg,W.QProgressDialog):
                C.QTimer.singleShot(100,press)
                return
            try:
                assert dlg,key
                print('Dialog',key,round(time.perf_counter()-started,2),flush=True)
                handler(dlg)
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(170,press)
        T.mouseClick(w.buttons[key],Q.LeftButton)
        assert not errors,errors
        print('Done',key,round(time.perf_counter()-started,2),flush=True)
    try:
        for cut in [False,True]:
            w.dirty=False;w.new()
            name='VectorCut' if cut else 'VectorExtrude'
            if cut:
                sk=M.sketch(w.d);M.profile(sk,'box',(200,200))
                pad=M.solid(sk,False,6)
                w.changed(pad);v.view('top')
                T.qWait(200)
                x,y=v.notes.project((100,100,6))
                T.mouseClick(v,Q.LeftButton,pos=C.QPoint(round(x),round(v.height()-1-y)))
                assert w.face
            def place(d):
                assert isinstance(d,UI.Editor)
                if source:
                    assert len(d.polys)==60 and d.outside=={6}
                b=next(b for b in d.findChildren(W.QPushButton) if b.text()=='Outline')
                T.mouseClick(b,Q.LeftButton)
                assert d.selected==d.outside
                T.mouseClick(next(b for b in d.findChildren(W.QPushButton) if b.text()=='All'),Q.LeftButton)
                d.nodes.setChecked(True)
                i=max(d.polys,key=lambda k:d.polys[k].area)
                d.sheet.index=i
                nodes=list(d.sheet.nodes(d.sheet.transforms()[1]))
                # Pick a well separated control instead of a tiny antenna.
                candidates=[v for v in nodes if v[2]] or nodes
                j,pt,_=max(candidates,key=lambda v:min((v[1]-q).manhattanLength() for k,q,_ in nodes if k!=v[0]))
                T.mousePress(d.sheet,Q.LeftButton,pos=pt.toPoint())
                T.mouseMove(d.sheet,pt.toPoint()+C.QPoint(1,3))
                T.mouseRelease(d.sheet,Q.LeftButton,pos=pt.toPoint()+C.QPoint(1,3))
                assert d.back.isEnabled()
                T.mouseClick(d.back,Q.LeftButton)
                assert not d.sheet.undo
                d.nodes.setChecked(False)
                if cut:T.mouseClick(next(b for b in d.findChildren(W.QPushButton) if b.text()=='Fit inside board'),Q.LeftButton)
                a=d.sheet.rect().center()
                T.mousePress(d.sheet,Q.LeftButton,pos=a)
                T.mouseMove(d.sheet,a+C.QPoint(15,6))
                T.mouseRelease(d.sheet,Q.LeftButton,pos=a+C.QPoint(15,6))
                assert d.fields['x'].value()>0
                d.fields['x'].setValue(0);d.fields['y'].setValue(0)
                d.fields['height'].setValue(150 if source else 75)
                T.qWait(150)
                shot('VectorBoard' if cut else 'VectorEditor',d)
                T.mouseClick(d.finish,Q.LeftButton)
            with patch.object(W.QFileDialog,'getOpenFileName',return_value=(path,'')),patch.object(W.QMessageBox,'warning',side_effect=lambda *a:print(a[-1])):
                action('Import Vector',place)
            s=w.item()
            assert V.sketch(s) and s.Shape.Area>0
            expected=240000-6*s.Shape.Area if cut else 3*s.Shape.Area
            def confirm(d):
                largest=next(b for b in d.findChildren(W.QCheckBox) if b.text()=='Keep largest solid only')
                if source:
                    assert largest.isVisible() and not largest.isChecked()
                    shot('PartsCut' if cut else 'PartsExtrude',d)
                T.mouseClick(d.apply,Q.LeftButton)
            action('Cut' if cut else 'Extrude',confirm)
            o=w.item()
            assert V.feature(o)
            import vector_display
            assert vector_display.cached(o) is not None
            print('PASS fast mesh',len(o.Proxy.display[1]),flush=True)
            if cut:assert (o.Shape.BoundBox.Center-pad.Shape.BoundBox.Center).Length<1e-6
            assert math.isclose(o.Shape.Volume,expected,rel_tol=1e-7),(o.Shape.Volume,expected)
            shot(name)
            print('PASS',name,len(o.Shape.Solids),o.Shape.Volume,flush=True)
            file=root/(name+'26.FCStd')
            w.d.saveAs(str(file))
            w.dirty=False
            w.new()
            w.load(file,True)
            o=w.d.getObject(name)
            assert math.isclose(o.Shape.Volume,expected,rel_tol=1e-7) and V.sketch(o.VectorProfile)
            print('PASS reopen',name,flush=True)
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
