import model as M, wood
import FreeCAD as A
from pathlib import Path
root=Path(__file__).parent

def measure(p,width,k):
    path=root/('Board-%d.dxf'%width)
    wood.export(p,path)
    raw=path.read_text().splitlines()
    loops=[]
    for code,value in zip(raw[::2],raw[1::2]):
        if (code,value)==('0','LWPOLYLINE'):loops.append([[],[]])
        if loops and code in ('10','20'):loops[-1][int(code)//10-1].append(float(value))
    assert len(loops)==2
    (x,y),(u,v)=loops
    values=[max(u)-min(u),max(v)-min(v),(max(x)+min(x))/2,(max(y)+min(y))/2,max(x)-min(x)]
    print('DXF width height cx cy diameter',values)
    assert all(abs(a-b)<.011 for a,b in zip(values,[width+k,120+k,60,40,22-k]))

d=A.newDocument()
s=M.sketch(d)
M.profile(s,'box',(200,120))
p=wood.apply(s,'Oak',3,90,.2)
h=M.sketch(d,face=M.topface(p))
M.profile(h,'circle',(60,40,22))
cut=M.solid(h,True,8,False,True)
measure(p,200,.2)
M.resize(s,next(i for i,c in enumerate(s.Constraints) if c.Name=='Width'),350)
wood.apply(cut,'Walnut',4,45,.2)
volume=cut.Shape.Volume
assert abs(volume-(350*120-121*3.14159265359)*4)<.001
wood.apply(p,'Walnut',4,45,.3)
assert abs(cut.Shape.Volume-volume)<1e-6
path=root/'Wood-Board.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
d.recompute()
assert d.Pad.BoardMaterial=='Walnut' and d.Pad.GrainAngle==45 and abs(d.Pocket.Shape.Volume-volume)<.001
measure(d.Pad,350,.3)
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Unsafe input accepted')
reject(lambda:wood.apply(d.Pad,'Oak',0,15,.2))
assert d.Pad.Length.Value==4 and d.Pad.BoardMaterial=='Walnut'
d.Pocket.Type='Length'
d.Pocket.Length=2
d.recompute()
reject(lambda:wood.flat(d.Pad))
print('PASS rejected zero thickness and blind pocket export')
d2=A.newDocument()
s=M.sketch(d2,'XZ')
M.profile(s,'box',(200,120))
p=M.solid(s,False,5)
assert wood.apply(p,'MDF',5,0,0)==p and abs(wood.flat(p).Area-24000)<.001
print('PASS END')
