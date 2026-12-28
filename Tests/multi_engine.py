import FreeCAD as A
import model as M, wood, wood_bend as B
from pathlib import Path
root=Path(__file__).parent
d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
M.profile(s,'box',(360,125))
p=wood.apply(s,'Oak',4,0,.2)
h=M.sketch(d,face=M.topface(p))
M.profile(h,'circle',(315,55,22))
src=M.solid(h,True,8,False,True)
def verify():
    o=B.feature(d)
    B.validate(o)
    assert len(o.Shape.Solids)==1 and o.Shape.isValid()
    print('volume error',o.Shape.Volume-src.Shape.Volume)
    assert abs(o.Shape.Volume-src.Shape.Volume)<.15
first=B.update(src,(True,70,70,16,True,0))
verify()
mid=B.update(src,(False,190,-45,12,False,12))
verify()
last=B.update(src,(True,270,85,15,False,0))
verify()
print('PASS three bends including oblique')
before=last.Shape.BoundBox.ZLength
others=B.spec(mid),B.spec(last)
B.update(src,(True,65,40,14,True,0),first)
verify()
assert others==(B.spec(mid),B.spec(last))
assert abs(last.Shape.BoundBox.ZLength-before)>.1
B.fold(d,True,mid)
assert [o.Flat for o in B.features(d)]==[False,True,False]
verify()
B.fold(d,True)
assert last.Shape.cut(src.Shape).Volume<.0001
B.fold(d,False)
verify()
print('PASS independent edit and partial and full unfold')
try:B.update(src,(False,60,90,12,False,90))
except ValueError:pass
else:raise AssertionError('crossing accepted')
assert len(B.features(d))==3
path=root/'Multi-Bend.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
src=d.Pocket
first,mid,last=B.features(d)
assert last.Previous==mid and mid.Previous==first
B.update(src,(False,185,50,11,False,10),mid)
verify()
wood.apply(d.Pad,'Oak',5,0,.2)
verify()
print('PASS crossing rejected, reopen, edit middle and thickness')
print('PASS END')
