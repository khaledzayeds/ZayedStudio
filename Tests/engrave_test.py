"""Exercise Arrange and both file buttons with a synthetic scored plate."""
from pathlib import Path
from PySide6 import QtCore as C,QtWidgets as W,QtTest
import traceback
from unittest.mock import patch
import engrave_engine,artwork
import ezdxf

def run(w):
    w.dirty=False
    w.new()
    plate,sub,data=engrave_engine.design(w.d)
    data['paths']=data['paths'][::10]
    obj=artwork.apply(plate,sub,data)
    w.changed(obj)
    w.ribbon(5)
    errors=[]
    root=Path(__file__).parent
    def click(b):
        W.QApplication.processEvents()
        assert b.isEnabled() and b.isVisible(),b.text()
        QtTest.QTest.mouseClick(b,C.Qt.LeftButton)
    def check():
        dlg=W.QApplication.activeModalWidget()
        try:
            dlg.kerf.setValue(.2)
            click(dlg.build)
            assert 'ENGRAVE 19' in dlg.info.text(),dlg.info.text()
            assert len(dlg.scene.items())==3
            QtTest.QTest.qWait(200)
            assert dlg.grab().save(str(root/'Laser42.png'))
            for btn,ext in zip(dlg.outputs,['dxf','svg']):
                file=root/('Laser42.'+ext)
                with patch.object(w,'output',return_value=file):click(btn)
                if ext=='dxf':
                    layers=[e.dxf.layer for e in ezdxf.readfile(file).modelspace()]
                    assert layers==['ENGRAVE']*19+['CUT']
                else:assert file.read_text().count('<polyline')==19
            dlg.turn.toggle()
            assert not any(b.isEnabled() for b in dlg.outputs)
        except Exception:errors.append(traceback.format_exc())
        finally:dlg.reject()
    C.QTimer.singleShot(500,check)
    click(w.buttons['Prepare for laser'])
    assert not errors,errors
    print('PASS END',flush=True)
