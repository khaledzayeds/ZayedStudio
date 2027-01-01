"""Linked vector profiles. Keep imported paths separate from the sketch solver."""
import json, math
from contextlib import nullcontext
from functools import lru_cache
import FreeCAD as App, Part
import model as M
import artwork
from Core import vector_art

V=App.Vector

def sketch(o):return isinstance(getattr(o,'Proxy',None),Profile)
def feature(o):return isinstance(getattr(o,'Proxy',None),Solid)

def classify(data):
    from shapely.geometry import Polygon
    polys={}
    for i,row in enumerate(data['paths']):
        points=row['points']
        if points[0]!=points[-1] or len(points)<4:continue
        p=Polygon(points)
        if p.is_valid and p.area>0:polys[i]=p
    if not polys:raise ValueError('No valid closed regions • مفيش محيط مقفول صالح')
    return polys

def outside(polys):
    # Test enclosing polygons first, with an index for large imports.
    from shapely.strtree import STRtree
    keys=list(polys)
    tree=STRtree(list(polys.values()))
    return {k for k,p in polys.items() if not any(
        polys[keys[j]].area>p.area for j in tree.query(p,predicate='within'))}

def region(data):
    from shapely import affinity
    polys=classify(data)
    active=[polys[i] for i in sorted(set(data['selected'])) if i in polys]
    if not active:raise ValueError('Choose a region • اختار منطقة')
    # Even-odd fill handles holes, islands and overlapping outlines in one pass.
    while len(active)>1:
        active=[a.symmetric_difference(b) for a,b in zip(active[::2],active[1::2])]+(active[-1:] if len(active)%2 else [])
    a=math.radians(data['angle'])
    c,s=math.cos(a),math.sin(a)
    w,h=data['width'],data['height']
    p=affinity.affine_transform(active[0],[w*c,-h*s,w*s,h*c,data['x'],data['y']])
    if p.is_empty or not p.is_valid or p.geom_type not in ('Polygon','MultiPolygon'):
        raise ValueError('Check overlapping contours • راجع تداخل المسارات')
    if data.get('scores'):
        from shapely.geometry import LineString
        stock=p.buffer(.05)
        if p.geom_type!='Polygon' or any(not stock.covers(LineString(pts))
                for _,pts in artwork.paths(dict(data,paths=data['scores']))):
            raise ValueError('Score outside panel • التحزيز خارج اللوح')
    return p

def panel_rotation(tilt):
    x,y=tilt
    return App.Rotation(V(1,0,0),x).multiply(App.Rotation(V(0,1,0),y))

def frame(o):
    if not o.VectorFace:
        frame=M.plane_frame(o.VectorPlane)
        frame.Base=frame.Rotation.multVec(V(0,0,getattr(o,'PlaneOffset',0.)))
        if hasattr(o,'PlaneOffset'):
            data=json.loads(o.VectorData)
            if any(data.get('tilt',())):
                center=V(data['x'],data['y'],0)
                pivot=frame.multVec(center)
                frame.Rotation=frame.Rotation.multiply(panel_rotation(data['tilt']))
                frame.Base=pivot-frame.Rotation.multVec(center)
        return frame
    target,names=o.VectorFace
    face,f=artwork.support(target,names[0])
    if (face.normalAt(0,0)-o.SupportNormal).Length>1e-5:
        raise ValueError('Support face changed • وجه اللوح اتغير')
    return f

def faces(p,f):
    from shapely.geometry.polygon import orient
    result=[]
    for poly in getattr(p,'geoms',[p]):
        poly=orient(poly)
        # FeaturePython owns the top-level placement. Bake the support frame
        # into the wires so it survives shape assignment and save/reopen.
        wires=[Part.makePolygon([f.multVec(V(x,y,0)) for x,y in ring.coords])
               for ring in (poly.exterior,*poly.interiors)]
        result.append(Part.Face(wires))
    shape=Part.makeCompound(result)
    if not math.isclose(shape.Area,p.area,rel_tol=1e-7,abs_tol=1e-7):
        raise ValueError('Profile area mismatch • راجع تفاصيل المحيط')
    return shape

def rectangular_stock(target,f):
    # Only use planar subtraction when the solid fills its local bounding box.
    local=target.Shape.copy()
    local.Placement=f.inverse().multiply(local.Placement)
    b=local.BoundBox
    if (len(local.Solids)!=1 or len(local.Faces)!=6 or abs(b.ZMax)>1e-6 or
            not math.isclose(local.Volume,b.XLength*b.YLength*b.ZLength,rel_tol=1e-10)):
        return None
    from shapely.geometry import box
    return box(b.XMin,b.YMin,b.XMax,b.YMax),b.ZLength

@lru_cache(maxsize=4)
def outline(encoded):
    return region(json.loads(encoded))

def prism(s,cut,depth,through):
    """Signed height measured from the sketch plane. None needs a CAD boolean."""
    if not s.VectorFace:
        if cut:raise ValueError('Import onto a face to cut • استورد على وش اللوح للقطع')
        return outline(s.VectorData),depth
    if cut and through:
        stock=rectangular_stock(s.VectorFace[0],frame(s))
        if stock:
            rect,t=stock
            profile=outline(s.VectorData)
            if not rect.contains_properly(profile):
                raise ValueError('Move inside the board • حرّك التصميم داخل اللوح')
            return rect.difference(profile),-t

def parts(p):
    return getattr(p,'geoms',[p])

def build(s,cut,depth,through,largest=False,proxy=None):
    if depth<=0:raise ValueError('Positive depth required • العمق لازم يبقى موجب')
    f=frame(s)
    normal=f.Rotation.multVec(V(0,0,1))
    target=s.VectorFace[0] if s.VectorFace else None
    spec=prism(s,cut,depth,through)
    if spec:
        p,h=spec
        if largest:p=max(parts(p),key=lambda poly:poly.area)
        base=faces(p,f) if cut or largest else s.Shape
        result=base.extrude(normal*h)
        expected=p.area*abs(h)
    else:
        if largest:raise ValueError('Keep largest requires a free extrusion or a rectangular through cut')
        if through and cut:depth=target.Shape.BoundBox.DiagonalLength+1
        tool=s.Shape.extrude(normal*(-depth if cut else depth))
        expected=s.Shape.Area*depth
        if target:
            old=target.Shape
            result=old.cut(tool) if cut else old.fuse(tool)
            if not result.isValid() or abs(result.Volume-old.Volume)<1e-7:
                raise ValueError('Check contact with stock • راجع تقاطع التصميم واللوح')
            expected=result.Volume
        else:result=tool
    count=len(result.Solids)
    if not count or (spec and count!=len(parts(p))) or not math.isclose(result.Volume,expected,rel_tol=1e-7,abs_tol=1e-7):
        raise ValueError('Invalid vector result • راجع المحيطات')
    if proxy is not None:proxy.prism=(p,f,h) if spec else None
    return result

class Profile:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        o.Shape=faces(outline(o.VectorData),frame(o))

class Solid:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        self.display=None
        o.Shape=build(o.VectorProfile,o.VectorCut,o.Depth.Value,o.Through,getattr(o,'KeepLargest',False),self)
        self.source=o.Shape

def save(doc,data,plane='XY',support=None,edit=None,batch=False):
    with (nullcontext() if batch else M.transaction(doc,'Vector Sketch')):
        o=edit
        if o is None:
            o=doc.addObject('Part::FeaturePython','VectorSketch')
            o.Label='Vector Sketch'
            for kind,key in [('String','VectorData'),('String','VectorPlane'),('LinkSub','VectorFace'),('Vector','SupportNormal')]:
                o.addProperty('App::Property'+kind,key,'Vector')
            o.VectorPlane=plane
            if support:
                target,sub=support
                o.VectorFace=(target,[sub])
                o.SupportNormal=target.Shape.getElement(sub).normalAt(0,0)
            o.Proxy=Profile()
        o.VectorData=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    return o

def apply(s,cut,depth,through=False,edit=None,largest=False,batch=False):
    d=s.Document
    with (nullcontext() if batch else M.transaction(d,'Vector Cut' if cut else 'Vector Extrude')):
        o=edit
        if not o:
            o=d.addObject('Part::FeaturePython','VectorCut' if cut else 'VectorExtrude')
            o.Label='Vector Cut' if cut else 'Vector Extrude'
            for kind,key in [('Link','VectorProfile'),('Bool','VectorCut'),('Length','Depth'),('Bool','Through')]:
                o.addProperty('App::Property'+kind,key,'Vector')
            o.VectorProfile=s
            o.VectorCut=cut
            o.Proxy=Solid()
        if 'KeepLargest' not in o.PropertiesList:
            o.addProperty('App::PropertyBool','KeepLargest','Vector')
        o.KeepLargest=largest
        o.Depth=depth
        o.Through=cut and through
        s.Visibility=False
        if s.VectorFace:s.VectorFace[0].Visibility=False
    return o
