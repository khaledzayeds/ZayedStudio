"""Reference layout, live shortcuts, placeholder state and real plane selection."""
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
from pathlib import Path
T=QtTest.QTest
Q=C.Qt
def run(w):
    w.new()
    def shot(name):
        T.qWait(250)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(Path(__file__).parent/(name+'.png')))
        print(name,w.size(),w.v.size(),w.actions.sizeHint(),w.strip.horizontalScrollBar().maximum(),[w.centralWidget().layout().itemAt(i).minimumSize().width() for i in range(w.centralWidget().layout().count())],flush=True)
        assert w.width()<=w.screen().availableGeometry().width()
    for i,name in [(0,'Design'),(1,'Assembly'),(4,'Manufacture')]:
        T.mouseClick(w.spaces[i],Q.LeftButton)
        assert w.spaces[i].isChecked()
        shot(name)
    w.spaces[0].click()
    assert not w.rowTools[0,'Fillet'].property('planned')
    assert 'Split' not in w.buttons
    assert not w.d.Objects
    for key in ('XZ','YZ','XY'):
        item=w.references[key]
        T.mouseClick(w.tree.viewport(),Q.LeftButton,pos=w.tree.visualItemRect(item).center())
        T.qWait(100)
        assert w.plane==key and w.tab==1,(w.plane,w.tab)
    w.commandSearch.setText('Rectangle')
    T.keyClick(w.commandSearch,Q.Key_Return)
    T.qWait(220)
    assert w.tab==1 and w.v.mode=='Rectangle'
    w.v.cancel()
    w.language()
    w.ribbon(1)
    shot('Arabic49')
    w.language()
    w.dirty=False
    print('PASS END')
