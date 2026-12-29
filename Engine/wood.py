"""One native first pad is the board. Only the laser paths use kerf."""
import math
import model as M
import Part
import zayed_panels as panels

materials={'MDF':(.84,.64,.44),'Birch plywood':(1.,.83,.59),'Oak':(.89,.60,.31),'Walnut':(.63,.36,.21)}

def tagged(o):
    return o is not None and o.TypeId==M.PAD and hasattr(o,'BoardMaterial')

def base(o):
    if not o or o.TypeId not in (M.PAD,M.CUT):return None
    b=M.owner(o)
    if b:
        first=M.features(b)[0]
        if tagged(first):return first

def source(o):
    b=M.owner(o) if o else None
    if b:
        seq=M.features(b)
        if not seq and o.TypeId==M.SK:return o
        if seq and (o in seq or o==seq[0].Profile[0]) and seq[0].TypeId==M.PAD:
            return seq[0]
    raise ValueError('Select a closed base sketch or extrusion • اختار اسكتش القاعدة أو البثق')

def apply(o,material,t,angle,kerf):
    o=source(o)
    if material not in materials or not (0<t<=1e6 and 0<=angle<=180 and 0<=kerf<=10):
        raise ValueError('Check board settings • راجع بيانات اللوح')
    def setup(p):
        if not tagged(p):
            for typ,key in [('String','BoardMaterial'),('Float','GrainAngle'),('Length','ToolKerf')]:
                p.addProperty('App::Property'+typ,key,'Wood')
            p.Label='Wood Base'
        p.BoardMaterial=material
        p.GrainAngle=angle
        p.ToolKerf=kerf
    if o.TypeId==M.SK:return M.solid(o,False,t,configure=setup)
    if o.Type!='Length' or any(key=='Length' for key,_ in o.ExpressionEngine):
        raise ValueError('Requires a simple extrusion • اختار بثق بطول مباشر')
    b=M.owner(o)
    with M.transaction(o.Document,'Wood Base'):
        setup(o)
        o.Length=t
        o.Document.recompute()
        M.check(b)
        seq=M.features(b)
        for prev,f in zip(seq,seq[1:]):
            if f.TypeId==M.CUT and prev.Shape.Volume-f.Shape.Volume<1e-7:
                raise ValueError('Cut missed • القطع خارج اللوح')
        flat(o,initial=True)
    return o

def flat(p,initial=False):
    b=M.owner(p)
    M.check(b)
    seq=M.features(b)
    error='Laser requires a flat board and through cuts only • الليزر يحتاج لوح مستوٍ وقطع نافذ فقط'
    if not initial and (b.Tip!=seq[-1] or any(f.TypeId!=M.CUT or f.Type!='ThroughAll' for f in seq[1:])):
        raise ValueError(error)
    s=(p if initial else b.Tip).Shape.copy()
    s.Placement=p.Profile[0].Placement.inverse().multiply(s.Placement)
    box=s.BoundBox
    top=[f for f in s.Faces if isinstance(f.Surface,Part.Plane) and abs(f.CenterOfMass.z-box.ZMax)<1e-5]
    if len(top)!=1 or abs(box.ZLength-p.Length.Value)>1e-5:raise ValueError(error)
    face=top[0]
    prism=face.extrude(M.V(0,0,-p.Length.Value))
    if abs(prism.Volume-s.Volume)>1e-5 or prism.cut(s).Volume>1e-5:raise ValueError(error)
    return face

def offset(w,r):
    if not r:return w
    area=Part.Face(w).Area
    for dist in (r,-r):
        try:
            q=w.makeOffset2D(dist,2)
            if len(q.Wires)!=1:continue
            v=q.Wires[0]
            if v.isClosed() and v.isValid() and (Part.Face(v).Area-area)*r>0 and abs(v.distToShape(w)[0]-abs(r))<1e-5:
                return v
        except (Part.OCCError,ValueError):pass
    raise ValueError('Offset failed. Check kerf • راجع عرض القطع')

def export(p,path):
    import living_hinge as H
    slots=H.cuts(p)
    face=flat(p)
    loops=[]
    for w in sorted(face.Wires,key=lambda w:w.isSame(face.OuterWire)):
        outer=w.isSame(face.OuterWire)
        wire=offset(w,p.ToolKerf.Value*(.5 if outer else -.5))
        pts=[(a.x,a.y) for a in wire.discretize(Deflection=.005)]
        if math.dist(pts[0],pts[-1])<1e-7:pts.pop()
        if len(pts)<3:raise ValueError('Contour too small • المسار صغير جدًا')
        loops.append(('CUT',pts))
    panels.write_paths(slots+loops,path,shared=True,open_count=len(slots))
