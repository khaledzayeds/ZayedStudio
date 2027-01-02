"""Exercise the empty review shortcut and inspect the saved adaptive assembly."""
from pathlib import Path
from PySide6 import QtCore as C,QtTest

def run(w):
    w.dirty=False
    w.new()
    w.ribbon(6)
    def click():
        QtTest.QTest.mouseClick(w.buttons['Interference'],C.Qt.LeftButton)
    click()
    assert not getattr(w,'edgeEditor',None)
    assert 'extrude' in w.statusBar().currentMessage()
    print('PASS empty review')
    w.load(Path(__file__).with_name('House55.FCStd'),True)
    w.ribbon(6)
    click()
    panel=w.edgeEditor
    try:
        for _ in range(500):
            if panel.pending is None:break
            QtTest.QTest.qWait(100)
        print(panel.info.text())
        assert len(panel.parts)==6 and 'Clashes 0' in panel.info.text()
    finally:panel.reject()
    print('PASS END')
