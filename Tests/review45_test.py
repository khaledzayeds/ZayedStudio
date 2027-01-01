"""Qt workflow with synthetic plates, or an owner-supplied local fixture."""
from PySide6 import QtCore as C,QtTest,QtWidgets as W,QtGui as G
import os,FreeCAD as A,Part
from pathlib import Path
import flat_ui,assembly_review
from unittest.mock import patch
T=QtTest.QTest

def run(w):
    path=os.getenv('STUDIO_ASSEMBLY')
    root=Path(path).parent if path else Path(__file__).parent
    def shot(name):
        T.qWait(250)
        image=w.grab()
        p=G.QPainter(image)
        p.drawPixmap(w.v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(w.v.winId())))
        p.end()
        assert image.save(str(root/(name+'.png')))
    if path:w.load(Path(path),True)
    else:
        w.new()
        for i,(x,y,z) in enumerate(((0,0,0),(20,10,2),(45,10,2))):
            o=w.d.addObject('Part::Feature','Plate')
            o.Shape=Part.makeBox(25,20,3,A.Vector(x,y,z))
        w.d.recompute()
        w.changed(o)
    w.ribbon(6)
    T.qWait(300)
    original={a:a.GetPosition() for a in w.v.items}
    w.buttons['Interference'].click()
    ed=w.edgeEditor
    assert isinstance(ed,assembly_review.Review)
    for _ in range(6000):
        if ed.pending is None:break
        T.qWait(40)
    print(ed.info.text(),flush=True)
    assert ed.pending is None and 'Pairs checked' in ed.info.text()
    assert ed.list.count()>=1
    if not path:assert ed.list.count()==1 and '50 mm' in ed.list.item(0).text()
    ed.list.setCurrentRow(0)
    assert len(ed.only)==2
    shot('Clash45')
    ed.reset()
    ed.slider.setValue(85)
    assert any(a.GetPosition()!=p for a,p in original.items())
    shot('Exploded45')
    ed.reject()
    assert all(a.GetPosition()==p for a,p in original.items())
    dlg=flat_ui.Layout(w)
    dlg.show()
    T.qWait(300)
    dlg.build.click()
    print(dlg.info.text(),flush=True)
    n=22 if path else 3
    assert len(dlg.placed)==n and dlg.parts.count()==n+1
    dlg.parts.setCurrentIndex(1)
    dlg.parts.setCurrentIndex(0)
    assert dlg.grab().save(str(root/'Sheet45.png'))
    with patch.object(w,'output',side_effect=lambda ext:str(root/('Sheet45.'+ext))):
        for b in dlg.outputs:b.click()
    import ezdxf
    from collections import Counter
    counts=Counter(e.dxf.layer for e in ezdxf.readfile(root/'Sheet45.dxf').modelspace())
    print(counts)
    assert counts==({'CUT':85,'ENGRAVE':187} if path else {'CUT':3})
    dlg.kerf.setValue(.12)
    assert not dlg.placed and all(not b.isEnabled() for b in dlg.outputs)
    dlg.close()
    w.dirty=False
    print('PASS END')
