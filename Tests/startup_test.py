"""Start the real desktop without the sample, with a shortcut during startup."""
import zayed_desktop as z
import tempfile
from pathlib import Path
from PySide6 import QtCore as C, QtTest
events=[]
def early():
    w=next(w for w in z.app.topLevelWidgets() if isinstance(w,z.Studio))
    assert not w.isEnabled()
    QtTest.QTest.keyClick(w,C.Qt.Key_S,C.Qt.ControlModifier)
    assert not w.d
    events.append('guard')
def ready():
    w=next(w for w in z.app.topLevelWidgets() if isinstance(w,z.Studio))
    if not w.isEnabled():return
    assert w.d and not w.d.FileName and w.tab==1
    events.append('fallback')
    w.close()
with tempfile.TemporaryDirectory() as folder:
    z.ROOT=Path(folder)
    C.QTimer.singleShot(0,early)
    timer=C.QTimer()
    timer.timeout.connect(ready)
    timer.start(300)
    C.QTimer.singleShot(45000,z.app.quit)
    z.main()
    assert events==['guard','fallback'],events
    print('PASS END')
