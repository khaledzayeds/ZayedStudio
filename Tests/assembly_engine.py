import FreeCAD as A
import assembly as J
from pathlib import Path
from itertools import combinations
root=Path(__file__).parent
d=J.create()
d.UndoMode=1
p=J.root(d)
def check():
    d.recompute()
    J.validate(d)
    w,y,z,t,*_=J.values(J.root(d))
    # 3 x walls, one back and two horizontal boards
    expected=w*y*z-(w-3*t)*(y-t)*(z-2*t)
    total=sum(o.Shape.Volume for o in J.parts(d))
    print('volume',total,expected,flush=True)
    assert abs(expected-total)<.001
    for a,b in combinations(J.parts(d),2):
        assert a.Shape.common(b.Shape).Volume<.0001,(a.Name,b.Name)
for spec in [(2,0,'Base'),(0,0,'Left'),(0,100,'Right'),(1,100,'Back'),(2,50,'Shelf'),(0,38,'Divider')]:
    o=J.update(d,panel=spec)
    print(o.Label,len(o.Shape.Faces),flush=True)
check()
a,b,c,e,s,f=[o.Name for o in J.parts(d)]
J.update(d,joins={J.key(a,b):'Tabs',J.key(b,e):'Butt',J.key(f,s):'Reverse'})
check()
J.update(d,vals=(460,200,300,8,25,.2))
check()
path=root/'Panel-Assembly.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
check()
J.export(d,root/'Panel-Assembly.dxf')
raw=(root/'Panel-Assembly.dxf').read_text().splitlines()
layers={}
for code,v in zip(raw[::2],raw[1::2]):
    if code=='8':
        layer=v
        layers.setdefault(v,[[],[]])
    if code in ('10','20'):layers[layer][int(code)//10-1].append(float(v))
assert len(layers)==6
for o in J.parts(d):
    axis=J.config(J.root(d))['boards'][o.Name][0]
    bb=o.Shape.BoundBox
    expected=[a+.2 for j,a in enumerate((bb.XLength,bb.YLength,bb.ZLength)) if j!=axis]
    actual=[max(v)-min(v) for v in layers[o.Name]]
    print(o.Label,actual)
    assert all(abs(x-y)<.0001 for x,y in zip(expected,actual))
print('PASS END')
