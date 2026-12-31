"""Verify local coordinates, embedded pixels and geometry separation."""
import FreeCAD as A
import model as M, sketch_picture as P
from PySide6 import QtGui as G

doc=A.newDocument()
doc.UndoMode=1
s=M.sketch(doc)
M.profile(s,'box',(45,20))
pad=M.solid(s,False,3)
im=G.QImage(320,160,G.QImage.Format_RGB32)
im.fill(G.QColor('#41c891'))
with M.transaction(doc,'Attach'):
    P.attach(s,P.encode(im),80,10,12,90,60,True)
def check():
    assert pad.Shape.isValid() and abs(pad.Shape.Volume-2700)<1e-6
    image=P.decode(s)
    assert image.pixelColor(10,10).name()=='#41c891'
    a,b,c,d=P.corners(s,image)
    assert abs((b-a).Length-80)<1e-6 and abs((c-a).Length-40)<1e-6
    assert ((a+d)*.5-s.Placement.multVec(A.Vector(10,12,0))).Length<1e-6
    assert (b-a-s.Placement.Rotation.multVec(A.Vector(0,80,0))).Length<1e-6
check()
with M.transaction(doc,'Hide'):s.TraceVisible=False
doc.undo()
doc.recompute()
assert s.TraceVisible
s.Placement=M.plane_frame('YZ')
doc.recompute()
check()
from pathlib import Path
file=str(Path(__file__).with_suffix('.FCStd'))
doc.saveAs(file)
A.closeDocument(doc.Name)
doc=A.openDocument(file)
s,pad=doc.Sketch,doc.Pad
check()
print('PASS END')
