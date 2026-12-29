"""Bridge between the bend tree, flat-stock coordinates and laser output."""
import math
from Core.hinges import DEFAULT,PATTERNS,generate
import wood, wood_bend as B
import model as M

KEYS=('HingePattern','HingePitch','SlotLength','SlotBridge','HingeMargin')

def settings(o):
    return tuple(getattr(o,k,v) for k,v in zip(KEYS,DEFAULT))

def zone(o):
    p=wood.base(o.Source)
    _,c,a,r,_,deg=B.spec(o)
    h=B.allowance(p.Length.Value,a,r)/2
    rot=B.A.Rotation(B.Z,deg)
    basis=B.A.Placement(rot.multVec(B.V(c,0,0)),rot)
    stock=B.local(o.Source,B.frame(o.Source).multiply(basis))
    b=stock.BoundBox
    box=B.Part.makeBox(2*h,b.YLength+2,b.ZLength+2,B.V(-h,b.YMin-1,b.ZMin-1))
    band=stock.common(box)
    if len(band.Vertexes)!=8 or len(band.Solids)!=1:raise ValueError(B.strip)
    def ends(x):
        ys=[v.Point.y for v in band.Vertexes if abs(v.Point.x-x)<1e-5]
        if len(ys)!=4:raise ValueError(B.strip)
        return min(ys),max(ys)
    return h,ends(-h),ends(h),p.ToolKerf.Value

def paths(o):
    config=settings(o)
    if config[0]=='Off':return []
    deg=math.radians(B.normal(B.spec(o)))
    co,si=math.cos(deg),math.sin(deg)
    c=o.Center.Value
    return [[((x+c)*co-y*si,(x+c)*si+y*co) for x,y in line]
            for line in generate(zone(o),config)]

def apply(o,config):
    generate(zone(o),config)
    with M.transaction(o.Document,'Living Hinge'):
        for key,value in zip(KEYS,config):
            if not hasattr(o,key):
                kind='String' if key==KEYS[0] else 'Float'
                o.addProperty('App::Property'+kind,key,'Living Hinge','',8)
            setattr(o,key,value)
        o.Document.recompute()
        B.validate(B.feature(o.Document))

def cuts(p):
    seq=B.features(p.Document)
    active=[(i,o) for i,o in enumerate(seq,1) if settings(o)[0]!='Off']
    if active and not all(o.Flat for o in seq):
        raise ValueError('Unfold all bends before DXF • افرد كل الثنيات قبل تصدير DXF')
    result=[]
    for i,o in active:
        B.validate(o)
        if wood.base(o.Source)!=p:raise ValueError('Check board • راجع اللوح')
        result.extend(('HINGE_%02d'%i,line) for line in paths(o))
    return result
