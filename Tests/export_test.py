"""Optional desktop integration check on a machine with Blender installed."""
from pathlib import Path
import tempfile, traceback
from PySide6 import QtTest

def run(w):
    try:
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            w.output=lambda ext:str(root/('sample.'+ext))
            for ext in ('STEP','STL'):
                w.export(ext)
                assert (root/('sample.'+ext)).stat().st_size>0
                print('PASS',ext)
            original=tempfile.tempdir
            try:
                tempfile.tempdir=folder
                w.blend()
                for _ in range(2400):
                    if not w.jobs:break
                    QtTest.QTest.qWait(100)
                assert not w.jobs
                target=root/'sample.blend'
                assert target.stat().st_size>0 and w.statusBar().currentMessage()==str(target)
                assert not any(p.is_dir() for p in root.iterdir())
                print('PASS Blender save, reopen and cleanup')
            finally:tempfile.tempdir=original
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:
        if 'output' in vars(w):del w.output
        w.testing=False
