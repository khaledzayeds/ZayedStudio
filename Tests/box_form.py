from PySide6.QtTest import QTest
from PySide import QtCore as C
from pathlib import Path
import traceback
from studio import App,Gui,box_ui,root
E=box_ui.E
here=root.parent
def run(z):
    out=here/'Tests'/'form.log'
    def note(*args):
        with out.open('a',encoding='utf-8') as f:print(*args,file=f,flush=True)
    def photo(name):
        Gui.updateGui()
        QTest.qWait(450)
        z.win.grab().save(str(here/'Tests'/name))
    z.testing=True
    try:
        d=App.ActiveDocument
        assert not d.Objects
        App.closeDocument(d.Name)
        z.ribbon(13)
        QTest.mouseClick(z.toolmap['Finger'],C.Qt.LeftButton)
        QTest.qWait(650)
        d=App.ActiveDocument
        note('start',E.sizes(d.BoxParameters))
        assert box_ui.isbox(d)
        photo('before.png')
        for key,num in [('Width',350),('Thickness',4)]:
            w=z.boxInputs[key]
            QTest.mouseClick(w.lineEdit(),C.Qt.LeftButton)
            w.selectAll()
            QTest.keyClicks(w.lineEdit(),str(num))
            QTest.mouseClick(z.boxApply,C.Qt.LeftButton)
            QTest.qWait(300)
            note('apply',key,E.sizes(d.BoxParameters))
            assert getattr(d.BoxParameters,key).Value==num
        path=here/'Tests'/'From-UI.FCStd'
        d.saveAs(str(path))
        App.closeDocument(d.Name)
        d=App.openDocument(str(path))
        d.recompute()
        box_ui.show(z)
        dst=here/'Tests'/'From-UI.dxf'
        E.export(d,dst)
        assert dst.read_bytes()==(here/'Box-350-4.dxf').read_bytes()
        photo('after.png')
        note('PASS UI and identical DXF',d.Name)
        App.closeDocument(d.Name)
        d=App.openDocument(str(here/'Box-200-3.FCStd'))
        box_ui.show(z)
        photo('manual-start.png')
        note('ready',E.sizes(d.BoxParameters))
    except Exception:note(traceback.format_exc())
    finally:z.testing=False
