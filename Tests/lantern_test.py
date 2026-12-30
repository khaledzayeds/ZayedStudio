"""Capture the actual Zayed Studio scene of the saved hanging lantern."""
from pathlib import Path
import traceback
from PySide6 import QtCore as C, QtGui as G, QtTest
from vtkmodules.vtkRenderingCore import vtkWindowToImageFilter
from vtkmodules.vtkIOImage import vtkPNGWriter

root=Path(__file__).parent


def run(w):
    try:
        w.dirty=False
        w.load(root/'Hilal.FCStd',True)
        w.ribbon(6)
        v=w.v
        assert len(v.scene)==11,len(v.scene)
        if v.gridOn:
            v.gridToggle()
        v.cam.SetFocalPoint(0,0,101)
        v.cam.SetPosition(235,-500,220)
        v.cam.SetViewUp(0,0,1)
        v.cam.SetParallelScale(121)
        v.draw()
        QtTest.QTest.qWait(650)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/'Hilal-Studio.png'))
        v.notes.remove()
        snap=vtkWindowToImageFilter()
        snap.SetInput(v.GetRenderWindow())
        snap.SetScale(2)
        snap.ReadFrontBufferOff()
        snap.Update()
        out=vtkPNGWriter()
        out.SetFileName(str(root/'Hilal.png'))
        out.SetInputConnection(snap.GetOutputPort())
        out.Write()
        v.draw()
        print('PASS END')
    except Exception:
        traceback.print_exc()
    finally:
        w.testing=False
