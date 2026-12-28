import math
import FreeCAD as App,Part
from Core.workshop import dimensions
import zayed_panels as box

FIELDS=('FlatLength','StockWidth','Gauge','CenterLine','InsideRadius','BendAngle','KFactor','Kerf')
DEFAULT=(260.,100.,2.,110.,6.,90.,.42,.15)
def values(o):
    return tuple(float(getattr(v,'Value',v)) for v in (getattr(o,key) for key in FIELDS))
def shape(params,flat=False):
    length,w,t,c,r,angle,k,kerf=params
    a,b,ba=dimensions(*params)
    if flat:return Part.makeBox(length,w,t)
    # The neutral length locates the tangent points; solids use the actual inner/outer radii.
    theta=math.radians(abs(angle))
    V=App.Vector
    def pt(x,z):return V(x,0,z if angle>0 else t-z)
    def arcpoint(rad,u):return pt(a+rad*math.sin(u),t+r-rad*math.cos(u))
    def end(rad):
        return arcpoint(rad,theta)+V(b*math.cos(theta),0,math.copysign(b*math.sin(theta),angle))
    def arc(rad,start,stop):
        return Part.Arc(arcpoint(rad,start),arcpoint(rad,theta/2),arcpoint(rad,stop)).toShape()
    line=Part.makeLine
    edges=[line(pt(0,0),pt(a,0)),arc(r+t,0,theta),line(arcpoint(r+t,theta),end(r+t)),
           line(end(r+t),end(r)),line(end(r),arcpoint(r,theta)),arc(r,theta,0),
           line(pt(a,t),pt(0,t)),line(pt(0,t),pt(0,0))]
    return Part.Face(Part.Wire(edges)).extrude(V(0,w,0))

class SingleBend:
    def dumps(self):return None
    def loads(self,x):pass
    def execute(self,obj):
        obj.Shape=shape(values(obj),obj.Flat)

def create():
    d=App.newDocument('ZayedSheet')
    o=d.addObject('Part::FeaturePython','SheetBend')
    for key,n in zip(FIELDS,DEFAULT):
        typ='Float' if key in ['BendAngle','KFactor'] else 'Length'
        o.addProperty('App::Property'+typ,key,'Sheet')
        setattr(o,key,n)
    o.addProperty('App::PropertyBool','Flat','Sheet')
    o.Flat=False
    o.Proxy=SingleBend()
    if App.GuiUp:
        o.ViewObject.Proxy=0
        o.ViewObject.ShapeColor=(.36,.68,.79)
    d.recompute()
    validate(o)
    return d

def validate(o):
    dimensions(*values(o))
    if 'Invalid' in o.State or o.Shape.isNull() or not o.Shape.isValid() or len(o.Shape.Solids)!=1:
        raise ValueError('Invalid sheet • المجسم غير صالح')

def change(o,params,flat):
    dimensions(*params)
    d=o.Document
    d.openTransaction('Zayed Sheet')
    try:
        for key,n in zip(FIELDS,params):setattr(o,key,n)
        o.Flat=flat
        d.recompute()
        validate(o)
        d.commitTransaction()
    except Exception:
        d.abortTransaction()
        d.recompute()
        raise

def export(o,path):
    validate(o)
    length,w,t,c,r,angle,k,kerf=values(o)
    x,y=length+kerf,w+kerf
    box.write_paths([('CUT',[(0.,0.),(x,0.),(x,y),(0.,y)])],path)

def sheet(d):
    if not d:return None
    obj=d.getObject('SheetBend')
    if obj and isinstance(getattr(obj,'Proxy',None),SingleBend):return obj
    return None

def material_area(d):
    o=sheet(d)
    if o:
        validate(o)
        length,w,*_=values(o)
        return length*w,[(length,w)]
    if d and d.getObject('BoxParameters'):
        dims=box.sizes(d.BoxParameters)
        return sum(o.Shape.Volume for o in box.panels(d))/dims[-1],[(dims[i],dims[j]) for i,j in [(0,1),(0,2),(1,2)]]
    return None,[]
