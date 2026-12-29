import FreeCAD as A
from pathlib import Path
from Core import coupons as K
import wood_bend as B, living_hinge as H
from hinge_lab import write
root=Path(__file__).parent
d=A.openDocument(str(root/'Living-Hinges.FCStd'))
o=B.features(d)[1]
zone=H.zone(o)
half,_,_,kerf=zone
for step,filename in [(None,'Hinge-Samples'),(.25,'Pitch-Samples')]:
    samples=K.compare(zone,K.variants(H.settings(o),step),70.)
    assert len(samples)==6 and not any(s.error for s in samples)
    file=root/(filename+'.dxf')
    write(samples,half,70.,30.,kerf,file)
    raw=file.read_text().splitlines()
    paths=[]
    for tag,v in zip(raw[::2],raw[1::2]):
        if tag=='0' and v=='LWPOLYLINE':paths.append([None,None,[]])
        if not paths:continue
        if tag=='8':paths[-1][0]=v
        if tag=='70':paths[-1][1]=int(v)
        if tag=='10':x=float(v)
        if tag=='20':paths[-1][2].append((x,float(v)))
    slots=paths[:-27]
    holes=paths[-27:-6]
    frames=paths[-6:]
    assert all(name=='CUT' and closed for name,closed,_ in holes+frames)
    assert all(not flag for _,flag,_ in slots)
    assert len(slots)==sum(len(s.paths) for s in samples)
    for sample,(_,_,frame) in zip(samples,frames):
        x,y=frame[0]
        a,b=frame[2]
        assert abs(a-x-(2*half+60+kerf))<1e-6 and abs(b-y-(70+kerf))<1e-6
        group=[pts for layer,_,pts in slots if layer=='HINGE_%02d'%sample.number]
        assert len(group)==len(sample.paths)
        assert all(x+30<u<a-30 and y<v<b for pts in group for u,v in pts)
        centers=sorted(set(pts[0][0] for pts in group))
        assert all(abs(t-s-sample.settings[1])<1e-6 for s,t in zip(centers,centers[1:]))
        tags=[pts for _,_,pts in holes if x<pts[0][0]<a and y<pts[0][1]<b]
        assert len(tags)==sample.number
        for pts in tags:
            assert all(x<u<x+30 and y<v<b for u,v in pts)
            assert abs(max(u for u,v in pts)-min(u for u,v in pts)-(3-kerf))<1e-6
    size=K.extent(6,half,70,30,kerf)
    assert all(abs(x-y)<1e-6 for x,y in zip(size,frames[-1][-1][2]))
    print(filename,'samples',len(samples),'open slots',len(slots),'closed boundaries',len(frames),'ID holes',len(holes),'bounds',size)
    chosen=[samples[0],samples[4]]
    openpaths,closed=K.layout(chosen,half,70,30,kerf)
    assert len(closed)==8 and set(x for x,_ in openpaths)=={'HINGE_01','HINGE_05'}
assert all(s.error for s in K.compare(zone,K.variants(('Straight',50.,10.,2.,1.)),70.))
print('PASS END')
