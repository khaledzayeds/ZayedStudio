"""Change a shared height through the sketch properties of the linked sample."""
from pathlib import Path
from PySide6 import QtWidgets as W,QtTest
import component_motion as CM
from house59_test import capture
root=Path(__file__).parent

def run(w):
    w.load(root/'House60.FCStd',True)
    w.ribbon(0)
    def change(n):
        w.pick('Sketch')
        w.managerPage(True)
        QtTest.QTest.qWait(240)
        jump=next(b for b in w.inspector.findChildren(W.QComboBox,'namedDimensions') if b.isVisible())
        index=jump.findText('PeakHeight')
        assert index>0
        jump.setCurrentIndex(index)
        jump.activated.emit(index)
        QtTest.QTest.qWait(220)
        key=next(i for i,c in enumerate(w.d.Sketch.Constraints) if c.Name=='PeakHeight')
        w.inputs[key].setValue(n)
        btn=next(b for b in w.inspector.findChildren(W.QPushButton) if b.isVisible() and b.text()=='Apply')
        btn.click()
        QtTest.QTest.qWait(300)
        assert abs(w.d.Sketch001.Shape.BoundBox.YMax-n)<1e-5
        assert len([o for o in w.d.Objects if CM.seated(o)])==2
        assert not any('Invalid' in x.State for x in w.d.Objects)
        print('PASS height field',n)
    change(80)
    change(85)
    w.pick('')
    capture(w,'House60.png')
    w.dirty=False
    print('PASS END')
