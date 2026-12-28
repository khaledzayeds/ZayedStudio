"""Validate stored solids and measured DXF paths with independent planar math."""
from pathlib import Path
import itertools,math
import zayed_panels as z
from shapely.geometry import Polygon,box,LineString
from shapely import affinity

def read_dxf(path,count=6):
    lines=Path(path).read_text(encoding='ascii').splitlines()
    assert len(lines)%2==0
    pairs=list(zip(map(int,lines[0::2]),lines[1::2]))
    assert pairs[pairs.index((9,'$INSUNITS'))+1]==(70,'4')
    k=pairs.index((2,'ENTITIES'))+1
    result={}
    while pairs[k]!=(0,'ENDSEC'):
        assert pairs[k]==(0,'LWPOLYLINE')
        k+=1
        pts=[]
        attrs={}
        while pairs[k][0]!=0:
            code,v=pairs[k]
            if code==10:
                k+=1
                assert pairs[k][0]==20
                pts.append((float(v),float(pairs[k][1])))
            else:attrs[code]=v
            k+=1
        assert int(attrs[70])==1 and len(pts)==int(attrs[90])
        assert attrs[8] not in result
        poly=Polygon(pts)
        assert poly.is_valid and poly.exterior.is_ccw and poly.area>0
        for other in result.values():assert not poly.intersects(other)
        result[attrs[8]]=poly
    assert len(result)==count and pairs[-1]==(0,'EOF')
    return result

def test(d,width,t,kerf,filename=None):
    assert z.sizes(d.BoxParameters)==(width,120,90,t)
    assert abs(d.BoxParameters.Kerf.Value-kerf)<1e-8
    solids=list(z.panels(d))
    assert len(solids)==6
    sizes=[width,120,90]
    shell=math.prod(sizes)-math.prod(k-2*t for k in sizes)
    total=sum(o.Shape.Volume for o in solids)
    assert abs(total-shell)<1e-4,(total,shell)
    for i,o in enumerate(solids):
        b=o.Shape.BoundBox
        for j,(a,c) in enumerate([(b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax)]):
            if i//2==j:
                assert abs(c-a-t)<.00001
                assert abs(a-(sizes[j]-t if i%2 else 0))<.00001
            assert a>=-.00001 and c<=sizes[j]+.00001
    print('valid volume',width,t,kerf,round(total,6),flush=True)
    if not filename:return
    paths=read_dxf(filename)
    checks=[]
    for idx,o in enumerate(solids):
        a=idx//2
        uv=[k for k in range(3) if k!=a]
        w,h=[sizes[k] for k in uv]
        face=max(o.Shape.Faces,key=lambda f:f.Area)
        model=Polygon([tuple(v.Point[k] for k in uv) for v in face.OuterWire.OrderedVertexes])
        actual=paths[o.Name]
        x0,y0,x1,y1=actual.bounds
        assert abs((x1-x0)-(w+kerf))<1e-6 and abs((y1-y0)-(h+kerf))<1e-6
        fixed=affinity.translate(actual,-x0-kerf/2,-y0-kerf/2).buffer(-kerf/2,join_style=2)
        assert fixed.is_valid and fixed.symmetric_difference(model).area<.0001
        assert fixed.hausdorff_distance(model)<.00001
        checks.append((o.Name,round(x1-x0,6),round(y1-y0,6),len(actual.exterior.coords)-1))
    print('measured',checks,flush=True)
    # Pairwise intersection of all solid BReps. Shell volume equality additionally rules out gaps.
    for a,b in itertools.combinations(solids,2):
        inter=a.Shape.common(b.Shape)
        assert inter.isNull() or abs(inter.Volume)<.00001,(a.Name,b.Name,inter.Volume)
    print('PASS all 15 intersections',flush=True)
    return checks
