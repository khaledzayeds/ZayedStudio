"""Check real VTK buffers, wood appearance and bilingual tool dialogs."""
from pathlib import Path
import traceback
import numpy as np
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W,QtTest
from vtkmodules.util.numpy_support import vtk_to_numpy
import wood,wood_view,forms_ui,workshop_ui
T=QtTest.QTest
root=Path(__file__).parent

def run(w):
    v=w.v
    def shot(file):
        v.draw();T.qWait(300)
        im=w.grab()
        painter=G.QPainter(im)
        painter.drawPixmap(v.mapTo(w,C.QPoint(0,0)),w.screen().grabWindow(int(v.winId())))
        painter.end()
        assert im.save(str(root/file))
    try:
        if w.ar:w.language()
        assert v.r.GetLights().GetNumberOfItems()==3
        w.load(root/'Star24.FCStd',True)
        volume=w.d.Artwork.Shape.Volume
        w.ribbon(4)
        samples=[]
        for key,angle in [('Oak',0),('Oak',90),('Walnut',30),('MDF',0),('Birch plywood',0)]:
            w.pick('Pad')
            w.board()
            combo=w.inputs['Material']
            combo.setCurrentIndex(combo.findData(key))
            w.inputs['Grain'].setValue(angle)
            T.mouseClick(w.boardApply,C.Qt.LeftButton)
            assert abs(volume-w.d.Artwork.Shape.Volume)<1e-4
            a=next(a for a,name in v.items.items() if name=='Artwork' and a.GetTexture())
            assert a.GetTexture() is wood_view.texture(key)
            pd=a.GetMapper().GetInput().GetPointData()
            uv=vtk_to_numpy(pd.GetTCoords()).copy()
            assert np.isfinite(uv).all() and np.ptp(vtk_to_numpy(pd.GetScalars())[:,0])>30
            samples.append(uv)
            v.view('iso')
            if key=='Oak' and not angle:
                w.d.saveAs(str(root/'Oak25.FCStd'))
                v.cam.SetParallelScale(v.cam.GetParallelScale()*.8)
                shot('Oak25.png')
            if key=='Walnut':shot('Walnut25.png')
            print('PASS',key,angle,flush=True)
        assert not np.allclose(samples[0],samples[1])
        assert wood_view.texture.cache_info().currsize==4
        w.dirty=False
        w.new()
        for arabic in [False,True]:
            if w.ar!=arabic:w.language()
            for dlg in (forms_ui.FormDialog(w,'Spline 3D'),workshop_ui.Pricing(w)):
                dlg.show();T.qWait(200)
                assert dlg.findChild(W.QLabel,'toolName')
                assert dlg.isRightToLeft()==arabic
                assert dlg.height()<=w.screen().availableGeometry().height()
                if isinstance(dlg,forms_ui.FormDialog):
                    if arabic:dlg.closed.setChecked(True)
                    assert dlg.grab().save(str(root/('SplineAR25.png' if arabic else 'Spline25.png')))
                dlg.reject()
        print('PASS English and Arabic tool windows')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
