import FreeCAD as A, math
import model as M,body_ops as B
from pathlib import Path
root=Path(__file__).parent
for op in B.OPS:
    d=A.newDocument()
    d.UndoMode=1
    a=B.new(d)
    s=M.sketch(d,body=a)
    M.profile(s,'box',(100,70))
    p=M.solid(s,False,20)
    b=B.new(d)
    h=M.sketch(d,body=b)
    M.profile(h,'circle',(60,30,36))
    q=M.solid(h,False,35)
    def check(o,height):
        area=math.pi*18**2
        expected={'Union':7000*height+(35-height)*area,'Subtract':(7000-area)*height,'Intersect':area*height}[op]
        assert abs(o.Shape.Volume-expected)<.001,(op,o.Shape.Volume,expected)
        assert o.Visibility and not o.Base.Visibility and not o.Tool.Visibility
    o=B.combine(op,a,b)
    check(o,20)
    print(op,o.Shape.Volume,flush=True)
    M.resize(p,-1,25)
    check(o,25)
    path=root/('Body-'+op+'.FCStd')
    d.saveAs(str(path))
    A.closeDocument(d.Name)
    d=A.openDocument(str(path))
    d.UndoMode=1
    o=d.getObject(op)
    check(o,25)
    M.resize(d.Pad,-1,15)
    check(o,15)
    A.closeDocument(d.Name)
print('PASS END')
