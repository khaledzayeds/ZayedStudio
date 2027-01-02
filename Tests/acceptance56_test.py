"""Two boards from an empty document using desktop controls and Qt mouse events."""
from pathlib import Path
from unittest.mock import patch
import traceback
from PySide6 import QtCore as C, QtWidgets as W, QtTest, QtGui as G
import component_motion as CM


T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent

def run(w):
    v=w.v
    w.new()
    w.ribbon(0)
    def click(b):
        T.qWait(130)
        assert b.isVisible() and b.isEnabled(),b.text()
        T.mouseClick(b,Q.LeftButton)
        T.qWait(180)
    def execute(b,fn):
        errors=[]
        def go():
            panel=getattr(w,"edgeEditor",None) or W.QApplication.activeModalWidget()
            try:fn(panel)
            except Exception:
                errors.append(traceback.format_exc())
                if panel:panel.reject()
        C.QTimer.singleShot(500,go)
        click(b)
        assert not errors,errors
    def shot(name):
        im=w.grab()
        p=G.QPainter(im)
        p.drawPixmap(v.mapTo(w,C.QPoint()),w.screen().grabWindow(int(v.winId())))
        p.end()
        assert im.save(str(root/(name+'56.png')))
    def point(x,y,z=0):
        v.r.SetWorldPoint(x,y,z,1)
        v.r.WorldToDisplay()
        a,b,_=v.r.GetDisplayPoint()
        scale=v.devicePixelRatioF()
        pos=C.QPoint(round(a/scale),round((v.GetRenderWindow().GetSize()[1]-1-b)/scale))
        assert v.rect().contains(pos),pos
        return pos
    def depth(panel):
        panel.length.setValue(3)
        T.qWait(400)
        click(panel.apply)
    for i,(a,b) in enumerate([((0,0),(100,60)),((10,0),(90,36))]):
        if i:click(w.rowTools[7,'New body'])
        click(w.rowTools[1,'Rectangle'])
        T.mousePress(v,Q.LeftButton,Q.NoModifier,point(*a))
        T.mouseMove(v,point(*b),30)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,point(*b))
        T.qWait(400)
        assert w.editing()
        click(w.rowTools[1,'Finish'])
        execute(w.rowTools[0,'Extrude'],depth)
        print('board',i,w.item().Shape.BoundBox,flush=True)
        assert abs(w.item().Shape.Volume-(100*60 if not i else 80*36)*3)<.01
    v.view('iso')
    T.qWait(200)
    T.mouseClick(v,Q.LeftButton,pos=point(50,10,3))
    T.qWait(250)
    assert w.face and w.guidance.isVisible()
    shot('Selection')
    click(w.selectionActions['Clear'])
    assert not w.face
    click(w.spaces[0])
    execute(w.send[0],lambda panel:click(panel.apply))
    parts=[o for o in w.d.Objects if CM.ours(o)]
    assert len(parts)==2
    node=w.nodes[parts[1].Name]
    w.tree.scrollToItem(node)
    T.mouseClick(w.tree.viewport(),Q.LeftButton,pos=w.tree.visualItemRect(node).center())
    T.qWait(200)
    def move(panel):
        panel.setValues([0,3.5,19.5,90,0,0])
        T.qWait(400)
        click(panel.apply)
    execute(w.rowTools[6,'Move component'],move)
    print('placed',parts[1].Shape.BoundBox)
    v.view('iso')
    click(w.rowTools[6,'Smart Joinery'])
    ed=w.edgeEditor
    for xyz in ((45,20,3.8),(60,10,3)):
        T.mouseClick(v,Q.LeftButton,pos=point(*xyz))
        T.qWait(450)
        print(ed.info.text())
    assert ed.apply.isEnabled(),ed.info.text()
    shot('Joint')
    click(ed.apply)
    assert not w.edgeEditor
    click(w.spaces[3])
    path=root/'Panels56.dxf'
    def export(panel):
        click(panel.build)
        assert len(panel.placed)==2,panel.info.text()
        assert not panel.outputs[0].isVisible()
        click(panel.nextStep)
        assert w.tab==5
        with patch.object(w,'output',return_value=str(path)) as output:
            click(panel.outputs[0])
            output.assert_called_once_with('dxf')
        panel.reject()
    execute(w.rowTools[5,'Prepare for laser'],export)
    print('DXF',path.stat().st_size)
    records=path.read_text().splitlines()
    blocks=[]
    for code,value in zip(records[::2],records[1::2]):
        if code=='0':blocks.append([])
        blocks[-1].append((code,value))
    dims=[]
    for block in blocks:
        if ('0','LWPOLYLINE') not in block:continue
        assert ('8','CUT') in block and ('70','1') in block
        xs,ys=([float(v) for k,v in block if k==axis] for axis in ('10','20'))
        dims.append(tuple(sorted((round(max(xs)-min(xs),4),round(max(ys)-min(ys),4)))))
    assert sorted(dims)==[(3,10)]*3+[(39,80),(60,100)],dims
    shot('Panels')
    w.d.saveAs(str(root/'Panels56.FCStd'))
    w.dirty=False
    print('PASS END')
