"""Actual Qt mouse events on a projected edge, face, preview and tree controls."""
from pathlib import Path
from unittest.mock import patch
import traceback,Part
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
import model as M,body_ops,FreeCAD as A
root=Path(__file__).parent
T=QtTest.QTest

def run(w):
    try:
        w.new()
        s=M.sketch(w.d)
        M.profile(s,'box',(100,60))
        b=M.solid(s,False,3)
        q=M.sketch(w.d,plane='XZ',body=body_ops.new(w.d))
        q.Placement=A.Placement(A.Vector(10,23,3),q.Placement.Rotation)
        q.setExpression('Placement.Base.z',b.Name+'.Length')
        M.profile(q,'box',(80,35))
        a=M.solid(q,False,3)
        a.setExpression('Length',b.Name+'.Length')
        w.changed(a)
        w.ribbon(6)
        def click(btn):T.mouseClick(btn,C.Qt.LeftButton)
        click(w.buttons['Smart Joinery'])
        T.qWait(450)
        ed=w.edgeEditor
        v=w.v
        def pick(x,y,z):
            v.r.SetWorldPoint(x,y,z,1)
            v.r.WorldToDisplay()
            a,b,_=v.r.GetDisplayPoint()
            scale=v.devicePixelRatioF()
            pos=C.QPoint(round(a/scale),round((v.GetRenderWindow().GetSize()[1]-1-b)/scale))
            T.mouseClick(v,C.Qt.LeftButton,pos=pos)
            T.qWait(320)
            print(pos,ed.links(),ed.info.text())
        pick(45,20,3.8)
        pick(60,10,3)
        assert ed.apply.isEnabled(),ed.info.text()
        assert tuple(v.r.GetViewport())==(0,0,1,1)
        def badge(target):
            x,y=next((x,y) for x,y,_,key in ed.hits if key==target)
            scale=v.devicePixelRatioF()
            pos=C.QPoint(round(x/scale),round((v.GetRenderWindow().GetSize()[1]-1-y)/scale))
            T.mouseClick(v,C.Qt.LeftButton,pos=pos)
            T.qWait(420)
        badge(1)
        assert ed.skipped=={1} and ed.apply.isEnabled()
        badge(1)
        assert not ed.skipped
        badge(ed.inputs['Width'])
        dlg=W.QApplication.activeModalWidget()
        assert isinstance(dlg,W.QInputDialog)
        dlg.setDoubleValue(11)
        dlg.accept()
        T.qWait(450)
        assert ed.inputs['Width'].value()==11
        cached=ed.cached
        ed.explode.click()
        assert ed.cached is cached and cached is not None
        T.qWait(450)
        assert ed.apply.isEnabled() and ed.explode.isChecked()
        ed.explode.click()
        T.qWait(450)
        for mode in (1,2,0):
            ed.mode.setCurrentIndex(ed.mode.findData(mode))
            T.qWait(650)
            assert ed.apply.isEnabled(),ed.info.text()
        ed.inputs['Count'].setValue(3)
        ed.inputs['Width'].setValue(45)
        T.qWait(350)
        assert not ed.apply.isEnabled()
        ed.inputs['Width'].setValue(10)
        ed.fitMode.setCurrentIndex(1)
        T.qWait(600)
        assert ed.apply.isEnabled(),ed.info.text()
        im=w.grab()
        painter=G.QPainter(im)
        painter.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        painter.end()
        assert im.save(str(root/'Panel37.png'))
        badge(1)
        click(ed.apply)
        assert list(w.d.SmartJoint.Skipped)==[1]
        assert len(v.scene)==2 and w.d.SmartJoint.Clearance==.2
        click(next(b for b in w.inspector.findChildren(W.QPushButton) if b.text()=='Edit joint'))
        T.qWait(400)
        ed=w.edgeEditor
        assert ed.skipped=={1}
        ed.restore()
        ed.fitMode.setCurrentIndex(0)
        T.qWait(600)
        click(ed.apply)
        assert w.edgeEditor is None and w.tree.isVisible()
        assert abs(w.d.SlotResult.Shape.Volume-17730)<1e-5
        path=root/'Smart36.FCStd'
        w.d.saveAs(str(path))
        w.dirty=False
        w.new()
        w.load(path,True)
        assert len(v.scene)==2
        from flat_parts import extract
        from Core.flat_layout import pack,write
        parts=extract(w.visible_objects(w.d),3,.16)
        assert len(parts)==2 and sum(len(p[1]) for p in parts)==5
        write(root/'Smart36.dxf',pack(parts,200,120,3),200,120)
        step=str(root/'Smart36.step')
        with patch.object(w,'output',return_value=step):w.export('STEP')
        assert len(Part.read(step).Solids)==2
        node=w.nodes['Pad']
        w.tree.scrollToItem(node)
        T.mouseClick(w.tree.viewport(),C.Qt.LeftButton,pos=w.tree.visualItemRect(node).center())
        w.inputs[-1].setValue(4)
        click(next(btn for btn in w.inspector.findChildren(W.QPushButton) if btn.text()=='Apply'))
        assert abs(w.d.SlotResult.Shape.Volume-(24000-480))<1e-5
        assert abs(w.d.TabResult.Shape.Volume-(80*4*35+480))<1e-5
        assert len(v.scene)==2
        w.pick('SlotResult')
        with patch.object(W.QMessageBox,'question',return_value=W.QMessageBox.Yes):w.deleteFeature()
        assert not w.d.getObject('SmartJoint') and len(v.scene)==2
        w.history(False)
        assert w.d.SmartJoint and len(v.scene)==2
        w.language()
        try:
            w.ribbon(6)
            assert any(b.text()=='تعشيق ذكي' for b in w.buttons.values())
        finally:w.language()
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
