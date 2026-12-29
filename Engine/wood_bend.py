"""Linked wood bends. Partition the flat stock, then pose the pieces about each hinge."""
import math
import FreeCAD as A, Part
import model as M, wood
V=A.Vector
Z=V(0,0,1)

def features(d):
    return [o for o in d.Objects if isinstance(getattr(o,'Proxy',None),Bend)]

def feature(d):
    seq=features(d)
    return seq[-1] if seq else None

def spec(o):
    return values(o)+(getattr(o,'NormalAngle',0. if o.Vertical else 90.),)

def normal(args):
    return args[5] if len(args)>5 else (0. if args[0] else 90.)

def line(a,b):
    deg=(math.degrees(math.atan2(a[0]-b[0],b[1]-a[1]))+45)%180-45
    if abs(deg)<2:deg=0.
    if abs(deg-90)<2:deg=90.
    rad=math.radians(deg)
    return deg,a[0]*math.cos(rad)+a[1]*math.sin(rad)

def values(o):
    return o.Vertical,o.Center.Value,o.BendAngle,o.InnerRadius.Value,o.SwapSide

def allowance(t,angle,r):
    return math.radians(abs(angle))*(r+t/2)

def frame(src):
    p=wood.base(src)
    if not p:raise ValueError('Select a Wood Base • اختار لوح خشب')
    return p.Profile[0].Placement

def local(src,placement):
    s=src.Shape.copy()
    s.Placement=placement.inverse().multiply(s.Placement)
    return s

def moved(s,pose):
    q=s.copy()
    q.Placement=pose.multiply(q.Placement)
    return q

clearance='Overlapping bend zones • مناطق الثني متداخلة'
strip='Keep the strip clear of holes and corners • ابعد الثنية عن الفتحات والأركان'

def curved(band,h,axis,direction,angle):
    # Straight boundary segments give linear axial limits along the flat strip.
    b=band.BoundBox
    def ends(x):
        ys=[p.Point.y for p in band.Vertexes if abs(p.Point.x-x)<1e-5]
        if len(ys)!=4:raise ValueError(strip)
        return min(ys),max(ys)
    left,right=ends(-h),ends(h)
    expected=h*(left[1]-left[0]+right[1]-right[0])*b.ZLength
    if len(band.Vertexes)!=8 or abs(expected-band.Volume)>1e-5 or any(not isinstance(f.Surface,Part.Plane) for f in band.Faces):
        raise ValueError(strip)
    def section(u):
        lo,hi=[l+(r-l)*u for l,r in zip(left,right)]
        pts=[V(-h,y,z) for y,z in [(lo,b.ZMin),(hi,b.ZMin),(hi,b.ZMax),(lo,b.ZMax)]]
        wire=Part.makePolygon(pts+[pts[0]])
        if u:wire.rotate(axis,direction,angle*u)
        return wire
    if max(abs(x-y) for x,y in zip(left,right))<1e-7:
        return Part.Face(section(0)).revolve(axis,direction,angle)
    count=max(6,math.ceil(angle/10))
    return Part.makeLoft([section(i/count) for i in range(count+1)],True,False)

def build(src,steps,quick=False):
    placement=frame(src)
    stock=local(src,placement)
    t=wood.base(src).Length.Value
    if abs(stock.BoundBox.ZLength-t)>1e-5 or M.owner(src).Tip!=src:
        raise ValueError('Board changed • راجع اللوح')
    # Each record holds flat footprint, unposed geometry, current rigid transform, is bend.
    pieces=[(stock,stock,A.Placement(),False)]
    for args,flat in steps:
        _,center,angle,r,swap=args[:5]
        if not (.1<=abs(angle)<=175 and r>0):raise ValueError('Check angle and radius • راجع الزاوية ونصف القطر')
        rot=A.Rotation(Z,normal(args)+(180 if swap else 0))
        basis=A.Placement(rot.multVec(V(-center if swap else center,0,0)),rot)
        inv=basis.inverse()
        h=allowance(t,angle,r)/2
        hit=None
        rest=[]
        for rec in pieces:
            part=moved(rec[0],inv)
            b=part.BoundBox
            if b.XMax < -h-1e-5 or b.XMin > h+1e-5:
                rest.append((rec,b.XMin>0))
                continue
            if hit or rec[3]:raise ValueError(clearance)
            hit=part,rec[2]
        if not hit:raise ValueError('Line outside board • الخط خارج اللوح')
        s,pose=hit
        b=s.BoundBox
        if b.XMin>=-h-.01 or b.XMax<=h+.01:
            raise ValueError('Check clearance or reduce radius • راجع المسافة أو قلل نصف القطر')
        def slice_part(x,end):
            q=s.common(Part.makeBox(end-x,b.YLength+2,t+2,V(x,b.YMin-1,b.ZMin-1)))
            if len(q.Solids)!=1:raise ValueError(strip)
            return q.Solids[0]
        band=slice_part(-h,h)
        fixed=moved(slice_part(b.XMin-1,-h),basis)
        moving=moved(slice_part(h,b.XMax+1),basis)
        axis=V(-h,0,b.ZMax+r if angle>0 else b.ZMin-r)
        direction=V(0,-1 if angle>0 else 1,0)
        arc=curved(band,h,axis,direction,abs(angle))
        turn=A.Placement(V(),A.Rotation(direction,abs(angle)),axis)
        shift=A.Placement(V(-2*h,0,0),A.Rotation())
        motion=A.Placement() if flat else basis.multiply(turn.multiply(shift)).multiply(inv)
        delta=pose.multiply(motion).multiply(pose.inverse())
        pieces=[(foot,q,delta.multiply(prev) if move else prev,isarc)
                for (foot,q,prev,isarc),move in rest]
        pieces.extend([(fixed,fixed,pose,False),(moving,moving,pose.multiply(motion),False),
                       (moved(band,basis),moved(band if flat else arc,basis),pose,True)])
    if all(flat for _,flat in steps):return src.Shape.copy()
    solids=[moved(q,pose) for _,q,pose,_ in pieces]
    if quick:return Part.makeCompound([moved(q,placement) for q in solids])
    result=solids[0].fuse(solids[1:]).removeSplitter()
    if len(result.Solids)!=1 or not result.isValid() or abs(result.Volume-stock.Volume)>max(.0001,stock.Volume*1e-6):
        raise ValueError('Invalid or colliding bends • راجع تداخل الثنيات')
    return moved(result,placement)

def shape(src,*args,flat=False):
    return build(src,[(args,flat)])

def history(o):
    steps=[]
    while o:
        steps.append((spec(o),o.Flat))
        o=getattr(o,'Previous',None)
    return steps[::-1]

class Bend:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        result=build(o.Source,history(o))
        if getattr(o,'HingePattern','Off')!='Off':
            import living_hinge as H
            H.paths(o)
        o.Shape=result
        o.Placement=result.Placement

def validate(o):
    if o and ('Invalid' in o.State or o.Shape.isNull()):
        raise ValueError('Bend no longer fits • الثنية خارج حدود اللوح أو بتتقاطع مع فتحة')

def preview(src,args,target=None):
    steps=[(args,False) if o==target else (spec(o),o.Flat if target else False) for o in features(src.Document)]
    if target is None:steps.append((args,False))
    return build(src,steps,quick=True)

def update(src,args,target=None,flat=False):
    d=src.Document
    seq=features(d)
    if (seq and seq[-1].Source!=src) or (target and target not in seq):raise ValueError('Check source')
    wood.flat(wood.base(src))
    preview(src,args,target)
    with M.transaction(d,'Wood Bend'):
        o=target
        if not o:
            for old in seq:old.Flat=False
            o=d.addObject('Part::FeaturePython','WoodBend')
            o.Label='Wood Bend '+str(len(seq)+1)
            for key,kind in [('Source','Link'),('Previous','Link'),('Center','Distance'),('Vertical','Bool'),('BendAngle','Float'),
                             ('InnerRadius','Length'),('SwapSide','Bool'),('Flat','Bool')]:
                o.addProperty('App::Property'+kind,key,'Bend')
            o.Source=src
            if seq:o.Previous=seq[-1]
            o.Proxy=Bend()
        if not hasattr(o,'NormalAngle'):o.addProperty('App::PropertyFloat','NormalAngle','Bend')
        o.NormalAngle=normal(args)
        o.Vertical,o.Center,o.BendAngle,o.InnerRadius,o.SwapSide=args[:5]
        o.Flat=flat
        src.Visibility=False
        last=feature(d)
        for item in features(d):item.Visibility=item==last
        d.recompute()
        for item in features(d):validate(item)
    return o

def apply(src,args,flat=False):
    return update(src,args,feature(src.Document),flat)

def fold(d,flat,target=None):
    with M.transaction(d,'Unfold' if flat else 'Fold'):
        for o in features(d):
            if not target or o==target:o.Flat=flat
        d.recompute()
        for o in features(d):validate(o)
