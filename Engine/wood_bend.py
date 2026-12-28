"""Single constant-width bend. Neutral plane at half thickness is a design assumption."""
import math
import FreeCAD as A, Part
import model as M, wood
V=A.Vector
Z=V(0,0,1)

def feature(d):
    return next((o for o in d.Objects if isinstance(getattr(o,'Proxy',None),Bend)),None)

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

def shape(src,vertical,center,angle,r,swap,flat=False):
    if not (.1<=abs(angle)<=175 and r>0):
        raise ValueError('Check angle and radius • راجع الزاوية ونصف القطر')
    # Local X crosses the bend, Y follows the line, Z is board normal.
    rot=A.Rotation(Z,(0 if vertical else 90)+(180 if swap else 0))
    origin=V(center,0,0) if vertical else V(0,center,0)
    placement=frame(src).multiply(A.Placement(origin,rot))
    s=local(src,placement)
    b=s.BoundBox
    t=wood.base(src).Length.Value
    if abs(b.ZLength-t)>1e-5 or M.owner(src).Tip!=src:
        raise ValueError('Board changed • راجع اللوح')
    h=allowance(t,angle,r)/2
    if b.XMin>=-h-.01 or b.XMax<=h+.01:
        raise ValueError('Move line inward or reduce radius • حرّك الخط للداخل أو قلل نصف القطر')
    def slab(x,end):
        return Part.makeBox(end-x,b.YLength+2,t+2,V(x,b.YMin-1,b.ZMin-1))
    band=s.common(slab(-h,h))
    bb=band.BoundBox
    if len(band.Solids)!=1 or abs(band.Volume-2*h*t*bb.YLength)>1e-5:
        raise ValueError('Need an uninterrupted straight strip • اختار شريط مستقيم بدون فتحات')
    if flat:return src.Shape.copy()
    fixed=s.common(slab(b.XMin-1,-h))
    moving=s.common(slab(h,b.XMax+1))
    axis=V(-h,0,b.ZMax+r if angle>0 else b.ZMin-r)
    direction=V(0,-1 if angle>0 else 1,0)
    corners=[V(-h,y,z) for y,z in [(bb.YMin,b.ZMin),(bb.YMax,b.ZMin),(bb.YMax,b.ZMax),(bb.YMin,b.ZMax)]]
    arc=Part.Face(Part.makePolygon(corners+[corners[0]])).revolve(axis,direction,abs(angle))
    moving.translate(V(-2*h,0,0))
    moving.rotate(axis,direction,abs(angle))
    result=fixed.fuse([arc,moving]).removeSplitter()
    if len(result.Solids)!=1 or not result.isValid() or abs(result.Volume-s.Volume)>max(.0001,s.Volume*1e-8):
        raise ValueError('Invalid bend • راجع الثنية')
    result.Placement=placement.multiply(result.Placement)
    return result

class Bend:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        result=shape(o.Source,*values(o),flat=o.Flat)
        o.Shape=result
        o.Placement=result.Placement

def validate(o):
    if o and ('Invalid' in o.State or o.Shape.isNull()):
        raise ValueError('Bend no longer fits • الثنية خارج حدود اللوح أو بتتقاطع مع فتحة')

def apply(src,args,flat=False):
    d=src.Document
    o=feature(d)
    if o and o.Source!=src:raise ValueError('One bend per board • ثنية واحدة لكل لوح')
    wood.flat(wood.base(src))
    shape(src,*args,flat=flat)
    with M.transaction(d,'Wood Bend'):
        if not o:
            o=d.addObject('Part::FeaturePython','WoodBend')
            o.Label='Wood Bend'
            for key,kind in [('Source','Link'),('Center','Distance'),('Vertical','Bool'),('BendAngle','Float'),
                             ('InnerRadius','Length'),('SwapSide','Bool'),('Flat','Bool')]:
                o.addProperty('App::Property'+kind,key,'Bend')
            o.Source=src
            o.Proxy=Bend()
        o.Vertical,o.Center,o.BendAngle,o.InnerRadius,o.SwapSide=args
        o.Flat=flat
        src.Visibility=False
        o.Visibility=True
        d.recompute()
        validate(o)
    return o
