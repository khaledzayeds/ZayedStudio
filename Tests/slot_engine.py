"""Rectangular through-slot mate with a nominal 6 by 3 mm tongue."""
import FreeCAD as A,Part
import slot_mate as S,model as M,flat_parts
from pathlib import Path
V=A.Vector
d=A.newDocument()
d.UndoMode=1
a=d.addObject('Part::Feature','Tab')
b=d.addObject('Part::Feature','Plate')
a.Shape=Part.makeBox(6,3,18,V(45,20,0))
def plate(x=14,gap=.2):
    return Part.makeBox(50,30,3).cut(Part.makeBox(6+gap,3+gap,5,V(x-3-gap/2,10-1.5-gap/2,-1)))
b.Shape=plate()
def ref(o):
    return o,next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if f.normalAt(0,0).z<-.999)
def args():
    slot=ref(b)
    return ref(a),slot,S.rim_name(b,next(S.openings(*slot))[0])
def check(x):
    o=d.SlotMate
    p=o.Shape.BoundBox.Center
    assert (p-V(x,10,9)).Length<1e-5,(x,p)
    assert abs(o.WidthGap-.2)<1e-5 and abs(o.StockGap-.2)<1e-5
    assert o.Interference<1e-6
    assert o.Shape.isValid()
    assert len(flat_parts.extract([o,b],3))==2
def rejects(**kwargs):
    try:S.solve(*args(),**kwargs)
    except ValueError:return
    raise AssertionError(kwargs)
original=a.Shape
a.Shape=original.fuse(Part.makeBox(.4,2,1,V(50.9,20.5,1)))
rejects(move_slot=False)
assert abs(S.solve(*args(),move_slot=False,press=.21)[3]-.2)<1e-5
a.Shape=original.fuse(Part.makeBox(3,.5,1,V(46,22.9,1)))
rejects(move_slot=False,press=.5)
a.Shape=original
rejects(minimum=.3)
rejects(offset=-4)
assert abs(S.solve(*args())[0].BoundBox.Center.x-59)<1e-5
o=S.apply(*args(),move_slot=False,minimum=.1)
check(14)
with M.transaction(d,'Move opening',b):b.Shape=plate(20)
check(20)
d.undo()
check(14)
d.redo()
check(20)
try:
    with M.transaction(d,'Too tight',b):b.Shape=plate(20,.05)
except ValueError:pass
else:raise AssertionError('Undersized opening')
check(20)
path=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(path)
A.closeDocument(d.Name)
d=A.openDocument(path)
a,b=d.Tab,d.Plate
assert S.ours(d.SlotMate)
check(20)
with M.transaction(d,'Resize after reopen',b):b.Shape=plate(23)
check(23)
S.apply(*args(),move_slot=False,flip=True,offset=.5,edit=d.SlotMate)
assert abs(d.SlotMate.Shape.BoundBox.ZMin+.5)<1e-6
print('PASS END')
