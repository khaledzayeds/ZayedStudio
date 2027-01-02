"""Play an order in the view, then verify restoration and the clash scan."""
from pathlib import Path
from PySide6 import QtCore as C, QtGui as G, QtTest
T=QtTest.QTest
root=Path(__file__).parent

def run(w):
    examples=[(root/'Hilal.FCStd',11),(root/'House55.FCStd',6)]
    local=root.parents[1]/'Manticore-check'/'Manticore48.FCStd'
    if local.exists():examples.append((local,22))
    for path,n in examples:
        if not path.exists():
            print('SKIP',path.name)
            continue
        w.load(path,True)
        w.ribbon(6)
        w.v.view('iso')
        old={a:(a.GetPosition(),a.GetVisibility()) for a in w.v.items}
        next(a for m in w.moreMenus for a in m.actions() if a.text()=='Assembly sequence').trigger()
        panel=w.edgeEditor
        assert len(panel.order)==n,(path,n,panel.order)
        print(path.name,panel.info.text(),flush=True)
        before=list(panel.order)
        panel.check.click()
        panel.check.click()
        assert panel.job is None and panel.order==before
        panel.check.click()
        for _ in range(1500):
            if panel.job is None:break
            T.qWait(100)
        print(path.name,panel.info.text(),flush=True)
        assert panel.refined and panel.job is None
        assert sum(k=='?' for _,k in panel.order)<={6:0,11:8,22:16}[n]
        if panel.order[0][1]=='?':assert '+Z' in panel.steps.item(0).toolTip()
        panel.slider.setValue(0)
        panel.play.click()
        for _ in range(100):
            T.qWait(50)
            if panel.slider.value()>=3:break
        assert panel.slider.value()>=3
        panel.play.click()
        paused=panel.slider.value()
        T.qWait(180)
        assert panel.slider.value()==paused
        panel.reorder(1)
        assert panel.manual
        panel.slider.setValue(panel.slider.maximum())
        T.qWait(180)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(root/(path.stem+'-sequence57.png')))
        panel.reject()
        assert all((a.GetPosition(),a.GetVisibility())==state for a,state in old.items())
        w.rowTools[6,'Interference'].click()
        review=w.edgeEditor
        for _ in range(1500):
            if review.pending is None:break
            T.qWait(100)
        print(path.name,review.info.text(),flush=True)
        assert review.pending is None and 'Pairs checked' in review.info.text()
        assert not review.groups
        review.reject()
        w.dirty=False
    print('PASS END')
