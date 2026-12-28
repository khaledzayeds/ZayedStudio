import FreeCAD as A
import model as M, wood, wood_bend as B
from pathlib import Path
import math
root=Path(__file__).parent
d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
M.profile(s,'box',(200,120))
p=wood.apply(s,'Oak',4,0,.2)
h=M.sketch(d,face=M.topface(p))
M.profile(h,'circle',(160,40,22))
src=M.solid(h,True,8,False,True)
args=(True,100,90,20,False)
o=B.apply(src,args)
def close(a,b):assert abs(a-b)<.0001,(a,b)
close(o.Shape.Volume,src.Shape.Volume)
close(o.Shape.BoundBox.XMax,100-11*math.pi/2+24)
close(o.Shape.BoundBox.ZMax,24+100-11*math.pi/2)
assert any(abs(getattr(f.Surface,'Radius',0)-11)<.001 and abs(f.Surface.Axis.x)>.999 for f in o.Shape.Faces)
print('PASS 90 degrees, tangent bounds, moving hole')
B.apply(src,args,True)
close(o.Shape.BoundBox.ZLength,4)
close(o.Shape.cut(src.Shape).Volume,0)
for params in [(False,80,-60,12,True),(True,110,45,16,True),args]:
    B.apply(src,params)
    close(o.Shape.Volume,src.Shape.Volume)
    assert o.Shape.isValid()
print('PASS unfold, horizontal, negative angle, swap, refold')
for x in (5,160):
    try:B.apply(src,(True,x,90,20,False))
    except ValueError:pass
    else:raise AssertionError('Invalid bend accepted')
assert B.values(o)==args
wood.apply(p,'Walnut',5,0,.2)
B.validate(o)
close(o.Shape.Volume,src.Shape.Volume)
path=root/'Wood-Bend.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
o=B.feature(d)
assert B.values(o)==args
B.apply(o.Source,(True,110,60,18,False))
B.validate(o)
close(o.Shape.Volume,o.Source.Shape.Volume)
print('PASS invalid bends rejected, thickness, reopen and edit')
print('PASS END')
