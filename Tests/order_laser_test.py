"""DXF shortcut and layout must include slots created after artwork."""
import order_engine as fixture
from PySide6 import QtCore as C,QtWidgets as W,QtTest
from pathlib import Path
from unittest.mock import patch
import smart_joint as J,Part,ezdxf,traceback
root=Path(__file__).parent
T=QtTest.QTest

def run(w):
    w.dirty=False
    w.new()
    rib=w.d.addObject('Part::Feature','Rib')
    rib.Shape=Part.makeBox(80,3,35,fixture.V(10,20,3))
    base=w.d.addObject('Part::Feature','BasePlate')
    base.Shape=Part.makeBox(100,60,3)
    art=fixture.decorate(base)
    key=next('Edge%d'%i for i,e in enumerate(rib.Shape.Edges,1) if e.Length>40 and abs(e.CenterOfMass.z-3)<1e-6)
    J.apply((rib,key),(art,fixture.face(art)),J.DEFAULTS)
    w.changed(w.d.SlotResult)
    w.ribbon(5)
    T.qWait(300)
    errors=[]
    path=root/'Order43.dxf'
    def check():
        dlg=W.QApplication.activeModalWidget()
        try:
            T.mouseClick(dlg.build,C.Qt.LeftButton)
            assert len(dlg.placed)==2,dlg.info.text()
            assert 'CUT 6' in dlg.info.text() and 'ENGRAVE 1' in dlg.info.text(),dlg.info.text()
            T.mouseClick(dlg.outputs[0],C.Qt.LeftButton)
            entities=list(ezdxf.readfile(path).modelspace())
            assert [e.dxf.layer for e in entities]==['ENGRAVE']+['CUT']*6
            assert dlg.grab().save(str(root/'Order43.png'))
        except Exception:errors.append(traceback.format_exc())
        finally:
            if dlg:dlg.reject()
    for key in ('DXF','Prepare for laser'):
        with patch.object(w,'output',return_value=path):
            C.QTimer.singleShot(450,check)
            T.mouseClick(w.buttons[key],C.Qt.LeftButton)
        assert not errors and path.exists(),errors
    print('PASS END',flush=True)
