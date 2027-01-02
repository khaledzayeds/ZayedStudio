"""Acceptance checks for the five workspaces at laptop resolution."""
from PySide6 import QtCore as C,QtTest,QtGui as G,QtWidgets as W
from pathlib import Path
T=QtTest.QTest
Q=C.Qt
def run(w):
    w.load(Path(__file__).with_name('House55.FCStd'),True)
    w.v.view('iso')
    w.pick('Body')
    w.nodes['Body'].setExpanded(True)
    w.tree.scrollToTop()
    w.managerPage(False)
    def shot(name):
        T.qWait(250)
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert im.save(str(Path(__file__).with_name(name+'56.png')))
    errors=[]
    for lang in ('EN','AR'):
        if (lang=='AR')!=w.ar:w.language()
        model=w.commandSearch.completer().model().stringList()
        assert all(k in model for k in ('Loft','Sweep','Revolve','Thicken','Ruled surface','Laser setup','Link dims','New Sketch','قص الزيادة','اسكتش جديد')),model
        for i in [0,1,2,3,4,0]:
            T.mouseClick(w.spaces[i],Q.LeftButton)
            T.qWait(90)
            assert w.spaces[i].isChecked() and w.tab==[0,6,21,26,5][i]
            assert w.guidance.isVisible() and w.guidance.text()
            if i==0:
                assert (0,'Loft') not in w.rowTools
                assert w.moreMenus
            if i==0:
                assert w.width()<=w.screen().availableGeometry().width()+1
                menu=w.mainMenu
                assert all(menu.rect().contains(menu.actionGeometry(a)) for a in menu.actions())
                before=w.commandSearch.geometry()
                w.upcoming.click()
                T.qWait(80)
                assert before==w.commandSearch.geometry(),(before,w.commandSearch.geometry())
                print('header',w.minimumSizeHint(),w.head.minimumSize(),w.utility.minimumSize(),w.width())
                assert w.roadmap.isVisible() and w.width()<=1366
                w.upcoming.click()
                w.tree.scrollToTop()
            for b in w.rowTools.values():assert b.text() in model,b.text()
            if i==1:
                assert not any(k in ('DXF','Prepare for laser') for _,k in w.rowTools)
            if i in (0,1):shot(lang+str(i))
            print(lang,i,w.size(),w.strip.horizontalScrollBar().maximum(),w.actions.sizeHint(),flush=True)
            if w.strip.horizontalScrollBar().maximum() or w.width()>1366:errors.append((lang,i,'width'))
            for b in w.strip.findChildren(W.QToolButton):
                if not b.isVisible():continue
                if b.property('planned') or b.width()<b.fontMetrics().horizontalAdvance(b.text())+8:errors.append((lang,i,b.text()))
        w.ribbon(1)
        T.qWait(130)
        groups={a.menu().title():[item.text() for item in a.menu().actions()]
                for menu in w.moreMenus for a in menu.actions() if a.menu()}
        assert set(groups[w.t('Pattern/تكرار')])=={w.t('Linear Pattern/تكرار خطي'),w.t('Circular Pattern/تكرار دائري')},groups
        for b in w.rowTools.values():assert b.text() in model,b.text()
        shot(lang+'Sketch')
        if w.strip.horizontalScrollBar().maximum():errors.append((lang,'sketch',w.actions.sizeHint()))
    if w.ar:w.language()
    w.ribbon(0)
    w.new()
    w.ribbon(0)
    T.mouseClick(w.rowTools[1,'Rectangle'],Q.LeftButton)
    assert w.tab==1 and w.v.mode=='Rectangle'
    w.v.cancel()
    assert not errors,errors
    print('PASS END')
