"""Drive the live assembly ribbon and embedded property manager."""
from pathlib import Path
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import traceback, model as M,body_ops as B,face_mate as F
T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent
def run(w):
    w.new()
    def plate(width,height,depth):
        s=M.sketch(w.d,body=B.new(w.d))
        M.profile(s,'box',(width,height))
        return M.solid(s,False,depth)
    a=plate(120,90,4)
    b=plate(72,36,6)
    w.changed(a)
    w.v.view('iso')
    for ar in (True,False):
        if w.ar!=ar:w.language()
        w.ribbon(6)
        T.qWait(250)
        assert not w.strip.horizontalScrollBar().maximum()
        assert w.guidance.isVisible()
        assert all(w.t(label) in w.commandSearch.completer().model().stringList()
                   for key,(label,_) in w.commandSpecs(6).items() if key.endswith('mate'))
        groups={m.parentWidget().parentWidget().findChild(W.QLabel).text():
                [a.text() for a in m.actions()] for m in w.moreMenus}
        mates=groups[w.t('Mates & Joinery/العلاقات والتعشيق')]
        for key in ('Angle mate','Width mate','Link dimensions','Concentric','Slot mate'):
            assert (6,key) in w.rowTools or w.t(w.commandSpecs(6)[key][0]) in mates,groups
    def test(label,edit=False):
        errors=[]
        def preview():
            panel=w.edgeEditor
            try:
                assert panel and panel.kind==label
                if label=='Angle':
                    panel.tilt.setValue(65 if edit else 40)
                T.qWait(400)
                assert panel.apply.isEnabled(),panel.info.text()
                if label=='Angle' and not edit:
                    im=w.grab()
                    p=G.QPainter(im)
                    p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
                    p.end()
                    assert im.save(str(root/'Angle57.png'))
                T.mouseClick(panel.apply,Q.LeftButton)
            except Exception:
                errors.append(traceback.format_exc())
                if panel:panel.reject()
        C.QTimer.singleShot(450,preview)
        if edit:w.editSketch()
        else:
            action=next(a for m in w.moreMenus for a in m.actions() if a.text()==label+' mate')
            action.trigger()
        assert not errors,errors
        assert F.ours(w.item()) and w.item().RelationKind==label
    test('Angle')
    assert w.item().Inclination==40
    test('Angle',True)
    assert w.item().Inclination==65
    w.history(False)
    assert w.d.FaceMate.Inclination==40
    w.d.saveAs(str(root/'Angle57.FCStd'))
    w.dirty=False
    print('PASS END')
