import FreeCAD as A
import wood,wood_bend as B,living_hinge as H
from pathlib import Path
import math
root=Path(__file__).parent
d=A.openDocument(str(root/'Multi-Bend.FCStd'))
d.UndoMode=1
seq=B.features(d)
configs=[('Straight',3.,20.,2.,2.),('Serpentine',2.5,18.,1.8,1.),('Hex',4.,16.,2.2,1.5)]
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Expected invalid choice')
for o,cfg in zip(seq,configs):
    H.apply(o,cfg)
    assert H.settings(o)==cfg
zone=H.zone(seq[1])
for style in H.PATTERNS[1:]:
    lines=H.generate(zone,(style,2.5,18.,2.,1.))
    assert lines and all(line[0]!=line[-1] for line in lines)
    print(style,len(lines))
reject(lambda:H.apply(seq[1],('Straight',.1,10.,2.,1.)))
reject(lambda:H.apply(seq[1],('Straight',12.,10.,2.,1.)))
assert H.settings(seq[1])==configs[1]
path=root/'Living-Hinges.dxf'
reject(lambda:wood.export(d.Pad,path))
B.fold(d,True)
print('PASS guards and full unfold')
d.saveAs(str(root/'Living-Hinges.FCStd'))
A.closeDocument(d.Name)
d=A.openDocument(str(root/'Living-Hinges.FCStd'))
seq=B.features(d)
assert [H.settings(o) for o in seq]==configs
wood.export(d.Pad,path)
raw=path.read_text().splitlines()
items=[]
for code,val in zip(raw[::2],raw[1::2]):
    if code=='0' and val=='LWPOLYLINE':items.append({'pts':[]})
    if not items:continue
    if code=='8':items[-1]['name']=val
    if code=='70':items[-1]['closed']=int(val)
    if code=='10':x=float(val)
    if code=='20':items[-1]['pts'].append((x,float(val)))
assert all(it['name']=='CUT' and it['closed']==1 for it in items[-2:])
expected=H.cuts(d.Pad)
assert len(items)==len(expected)+2
for it,(layer,line) in zip(items,expected):
    assert it['name']==layer and not it['closed'] and len(it['pts'])==len(line)
    for (x,y),q in zip(it['pts'],line):
        assert math.dist((x,y),q)<1e-8
        assert 0<x<360 and 0<y<125 and math.hypot(x-315,y-55)>11
for i,(o,config) in enumerate(zip(seq,configs),1):
    group=[v['pts'] for v in items if v['name']=='HINGE_%02d'%i]
    deg=math.radians(o.NormalAngle)
    u,v=math.cos(deg),math.sin(deg)
    cols=sorted(set(round(q[0][0]*u+q[0][1]*v,6) for q in group))
    assert len(cols)>=2 and all(abs(y-x-config[1])<.00001 for x,y in zip(cols,cols[1:]))
    print('DXF',i,len(group),'pitch',cols[1]-cols[0])
assert abs(items[1]['pts'][0][1]-items[0]['pts'][-1][1]-2.2)<1e-6
print('PASS reopen, measured spacing and bridge, all vertices match',len(expected))
before=H.paths(seq[1])
H.apply(seq[0],H.DEFAULT)
assert H.paths(seq[1])==before and not H.paths(seq[0])
B.fold(d,False)
B.fold(d,True)
assert H.paths(seq[1])==before
print('PASS END')
