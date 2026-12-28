"""Linked, standalone OCCT features in the active FreeCAD document."""
import FreeCAD as App, Part
from model import transaction, SK
V=App.Vector
CURVES=('Spline 3D','Polyline 3D','Bezier')
LOFTS=('Loft','Surface loft','Ruled surface')
SWEEPS=('Sweep','Surface sweep')
SOLIDS=('Loft','Sweep','Revolve')
def ours(o):
    return isinstance(getattr(o,'Proxy',None),Form)
def source(o):
    return o.TypeId==SK or (ours(o) and o.Operation in CURVES)
def wire(s):
    if not source(s) or 'Invalid' in s.State or s.Shape.isNull():
        raise ValueError('Invalid profile • مقطع غير صالح')
    groups=Part.sortEdges(s.Shape.Edges)
    if len(groups)!=1:raise ValueError('Use one connected contour • استخدم مسار واحد متصل')
    w=Part.Wire(groups[0])
    if not w.isValid():raise ValueError('Invalid wire • مسار غير صالح')
    return w
def build(mode,refs=(),points=(),axis='Z',angle=360,ruled=False,closed=False):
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
    if len(set(s.Name for s in refs))!=len(refs):raise ValueError('Repeated section • مقطع مكرر')
    ws=[wire(s) for s in refs]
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
class Form:
    def execute(self,o):
        o.Shape=build(o.Operation,o.Sources,o.Points,o.Axis,o.Degrees,o.Straight,o.Closed)
def check(d):
    for o in d.Objects:
        if ours(o) and ('Invalid' in o.State or o.Shape.isNull() or not o.Shape.isValid()):
            raise ValueError(o.Label+' • '+o.getStatusString())
def change(d,mode,refs=(),points=(),axis='Z',angle=360,ruled=False,closed=False,obj=None):
    build(mode,refs,points,axis,angle,ruled,closed)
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
        o.Sources=list(refs)
        o.Points=list(points)
        o.Axis=axis
        o.Degrees=angle
        o.Straight=ruled
        o.Closed=closed
        d.recompute()
        check(d)
        if App.GuiUp:
            for s in refs:s.Visibility=False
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
