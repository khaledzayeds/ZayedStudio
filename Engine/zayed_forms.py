"""Linked, standalone OCCT features in the active FreeCAD document."""
import FreeCAD as App, Part
from model import transaction, SK
V=App.Vector
CURVES=('Spline 3D','Polyline 3D','Bezier')
LOFTS=('Loft','Surface loft','Ruled surface')
SWEEPS=('Sweep','Surface sweep')
SOLIDS=('Loft','Sweep','Revolve')
SURFACES=('Surface loft','Surface sweep','Ruled surface','Planar face','Guided patch')
def surface(o):
    return ours(o) and o.Operation in SURFACES and o.Shape.Faces and not o.Shape.Solids
def ours(o):
    return isinstance(getattr(o,'Proxy',None),Form)
def source(o):
    return o.TypeId==SK or (ours(o) and o.Operation in CURVES)
def wire(s):
    if isinstance(s,tuple):
        obj,key=s
        if not obj or 'Invalid' in obj.State:raise ValueError('Missing source')
        element=obj.Shape.getElement(key)
        if element.ShapeType=='Face':return element.OuterWire
        if element.ShapeType=='Edge':return Part.Wire([element])
        raise ValueError('Select an edge or face')
    if not source(s) or 'Invalid' in s.State or s.Shape.isNull():
        raise ValueError('Invalid profile • مقطع غير صالح')
    groups=Part.sortEdges(s.Shape.Edges)
    if len(groups)!=1:raise ValueError('Use one connected contour • استخدم مسار واحد متصل')
    w=Part.Wire(groups[0])
    if not w.isValid():raise ValueError('Invalid wire • مسار غير صالح')
    return w
def patch(points,angle):
    # Each row specifies corresponding poles of the left, middle and right
    # Bezier rails. Solve the quadratic transverse pole so S(u,.5) hits M(u).
    n=len(points)//3
    if len(points)!=3*n or not 2<=n<=10:
        raise ValueError('Use 2–10 rows of three XYZ points • مطلوب من صفين إلى عشرة')
    poles=[]
    for i in range(0,len(points),3):
        a,m,b=points[i:i+3]
        if min((a-m).Length,(b-m).Length,(a-b).Length)<.001:
            raise ValueError('Separate the three rails • افصل خطوط التوجيه')
        poles.append([a,m*2-(a+b)*.5,b])
    bs=Part.BSplineSurface()
    bs.buildFromPolesMultsKnots(poles,[n,n],[3,3],[0.,1.],[0.,1.],False,False,n-1,2)
    face=bs.toShape()
    if face.Area<1e-7 or not face.isValid():raise ValueError('Invalid patch • راجع السطح')
    face.rotate(V(),V(0,0,1),angle)
    return face

def offset(base,thickness):
    result=base.makeOffsetShape(thickness,1e-5,fill=True)
    if result.isNull() or len(result.Solids)!=1 or not result.isValid() or result.Volume<=1e-8:
        raise ValueError('Reduce thickness or reverse direction • قلل السمك أو اعكس الاتجاه')
    return result

def build(mode,refs=(),points=(),axis='Z',angle=360,ruled=False,closed=False,overrides=None,thickness=1):
    if mode=='Guided patch':
        face=patch(points,angle)
        return offset(face,thickness) if thickness else face
    if mode=='Thicken':
        if len(refs)!=1 or not surface(refs[0]) or 'Invalid' in refs[0].State or abs(thickness)<.001:
            raise ValueError('Choose a surface and nonzero thickness • اختار سطح وسمك غير صفري')
        return offset(refs[0].Shape,thickness)
    if mode in CURVES:
        pts=list(points)
        if len(pts)<(2 if mode=='Polyline 3D' else 3) or any((p-q).Length<1e-6 for i,p in enumerate(pts) for q in pts[:i]):
            raise ValueError('Use distinct points • راجع عدد النقاط والتكرار')
        if mode=='Polyline 3D':return Part.makePolygon(pts+pts[:1] if closed else pts)
        if mode=='Bezier':
            curve=Part.BezierCurve()
            curve.setPoles(pts+pts[:1] if closed else pts)
        else:
            curve=Part.BSplineCurve()
            curve.interpolate(Points=pts,PeriodicFlag=closed)
        return Part.Wire([curve.toShape()])
    ids=[(s[0].Name,s[1]) if isinstance(s,tuple) else (s.Name,'') for s in refs]
    if len(set(ids))!=len(refs):raise ValueError('Repeated section • مقطع مكرر')
    ws=[overrides[s] if overrides and s in overrides else wire(s) for s in refs]
    if mode=='Round sweep':
        if len(ws)!=1 or ws[0].isClosed() or thickness<=0:
            raise ValueError('Select an open path and positive diameter • اختار مسار مفتوح وقطر موجب')
        edge=ws[0].OrderedEdges[0]
        t=edge.FirstParameter if edge.Orientation=='Forward' else edge.LastParameter
        circle=Part.Wire([Part.makeCircle(thickness/2,edge.valueAt(t),edge.tangentAt(t))])
        tube=ws[0].makePipeShell([circle],True,False)
        if not tube.isValid() or len(tube.Solids)!=1 or tube.Volume<=1e-8:
            raise ValueError('Check curvature and diameter • راجع الانحناء والقطر')
        return tube
    if mode in SOLIDS and any(not w.isClosed() for w in (ws if mode=='Loft' else ws[:1])):
        raise ValueError('Solid needs closed sections • اقفل محيط المقطع أولا')
    if mode in LOFTS and len(ws)>=2:
        if len(set(w.isClosed() for w in ws))!=1:raise ValueError('Use similar sections • لا تخلط مسارات مفتوحة ومغلقة')
        shape=Part.makeLoft(ws,mode=='Loft',ruled or mode=='Ruled surface')
    elif mode in SWEEPS and len(ws)==2:
        shape=ws[1].makePipeShell([ws[0]],mode=='Sweep',False)
    elif mode=='Revolve' and len(ws)==1 and 0<angle<=360:
        shape=Part.Face(ws[0]).revolve(V(),dict(X=V(1,0,0),Y=V(0,1,0),Z=V(0,0,1))[axis],angle)
    elif mode=='Planar face' and len(ws)==1 and ws[0].isClosed():shape=Part.Face(ws[0])
    else:raise ValueError('Check sections or angle • راجع المقاطع والزاوية')
    if shape.isNull() or not shape.isValid() or shape.Area<1e-8 or (mode in SOLIDS and (len(shape.Solids)!=1 or shape.Volume<1e-8)):
        raise ValueError('Invalid result • راجع موضع المقاطع واتجاه المسار والمحور')
    return shape
def sections(o):
    links=getattr(o,'SectionLinks',[])
    if not links:return list(o.Sources)
    refs=[]
    for s,names in links:
        if isinstance(names,str):names=[names]
        refs.extend((s,key) if key else s for key in (names or ['']))
    return refs

class Form:
    def execute(self,o):
        o.Shape=build(o.Operation,sections(o),o.Points,o.Axis,o.Degrees,o.Straight,o.Closed,
                      thickness=getattr(o,'SignedThickness',1))
def check(d):
    for o in d.Objects:
        if ours(o) and ('Invalid' in o.State or o.Shape.isNull() or not o.Shape.isValid()):
            raise ValueError(o.Label+' • '+o.getStatusString())
def change(d,mode,refs=(),points=(),axis='Z',angle=360,ruled=False,closed=False,obj=None,thickness=1):
    build(mode,refs,points,axis,angle,ruled,closed,thickness=thickness)
    with transaction(d,mode):
        o=obj
        if o is None:
            o=d.addObject('Part::FeaturePython','Z'+mode.replace(' ',''))
            for typ,k in [('String','Operation'),('LinkList','Sources'),('VectorList','Points'),('String','Axis'),('Float','Degrees'),('Bool','Straight'),('Bool','Closed')]:
                o.addProperty('App::Property'+typ,k,'Studio')
                o.setEditorMode(k,1)
            o.Operation=mode
            o.Proxy=Form()
            if App.GuiUp:
                v=o.ViewObject
                v.Proxy=0
                v.ShapeColor=(.28,.76,.74) if mode in SOLIDS else (.98,.65,.29)
                v.LineColor=(.06,.24,.32)
                v.LineWidth=3 if mode in CURVES else 1.5
                if mode not in SOLIDS and mode not in CURVES:v.Lighting='Two side'
        if mode in ('Thicken','Guided patch','Round sweep'):
            if obj is None:
                o.addProperty('App::PropertyFloat','SignedThickness','Studio')
                o.setEditorMode('SignedThickness',1)
            o.SignedThickness=thickness
        if any(isinstance(s,tuple) for s in refs):
            if not hasattr(o,'SectionLinks'):o.addProperty('App::PropertyLinkSubList','SectionLinks','Studio')
            o.SectionLinks=[s if isinstance(s,tuple) else (s,'') for s in refs]
        elif hasattr(o,'SectionLinks'):o.SectionLinks=[]
        o.Sources=list(dict.fromkeys(s[0] if isinstance(s,tuple) else s for s in refs))
        o.Points=list(points)
        o.Axis=axis
        o.Degrees=angle
        o.Straight=ruled
        o.Closed=closed
        d.recompute()
        check(d)
        for child in o.InListRecursive:
            if 'Invalid' in child.State:
                raise ValueError(child.Label+' • '+child.getStatusString())
        if App.GuiUp:
            for s in o.Sources:
                if source(s):s.Visibility=False
            o.Visibility=True
    return o
def move(s,base):
    if s.TypeId!=SK or s.MapMode!='Deactivated':
        raise ValueError('Free sketch only • اختار اسكتش غير مرتبط بوجه')
    with transaction(s.Document,'Move section'):
        p=s.Placement
        p.Base=base
        s.Placement=p
        s.Document.recompute()
        check(s.Document)
