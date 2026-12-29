"""Desktop failure handling in a dedicated test window."""
from pathlib import Path
import traceback,tempfile
from PySide6 import QtTest,QtWidgets as W,QtCore as C
import export_ui as exports
T=QtTest.QTest

def run(w):
    try:
        assert exports.version(Path('Blender 4.10/blender.exe'))>exports.version(Path('Blender 4.9/blender.exe'))
        with tempfile.TemporaryDirectory() as td:
            original=tempfile.tempdir
            try:
                tempfile.tempdir=td
                exports.start_blender(w,Path(td)/'missing.exe',str(Path(td)/'unused.blend'))
                for _ in range(100):
                    if not w.jobs:break
                    T.qWait(50)
                assert not w.jobs and not list(Path(td).iterdir())
            finally:tempfile.tempdir=original
        print('PASS missing Blender cleanup and version ordering')
        w.new()
        T.qWait(150)
        w.buttons['Rectangle'].click()
        x,y=w.v.notes.project((0,0,0))
        T.mouseClick(w.v,C.Qt.LeftButton,C.Qt.NoModifier,C.QPoint(round(x),round(w.v.height()-1-y)))
        T.keyClicks(w.v,'--2..5-')
        assert w.v.numeric.values[0]=='-2.5',w.v.numeric.values
        T.keyClick(w.v,C.Qt.Key_Escape)
        print('PASS guarded numeric input')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
