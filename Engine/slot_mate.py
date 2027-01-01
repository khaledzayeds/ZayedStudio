"""Rigid, centred placement of a rectangular tab tip in an existing opening."""
import FreeCAD as A, Part
import model as M, face_mate as F
V=A.Vector
EPS=.001

def ours(o):return isinstance(getattr(o,'Proxy',None),Slot)

def rectangle(obj,face,wire):
    edges=wire.Edges
    if (not isinstance(face.Surface,Part.Plane) or len(edges)!=4
            or not all(isinstance(e.Curve,Part.Line) for e in edges)):
        raise ValueError('Choose a rectangular end or opening • اختار طرف أو فتحة مستطيلة')
    edges.sort(key=lambda e:e.Length)
    h,w=edges[0].Length,edges[3].Length
    if min(h,w-h)<EPS or abs(edges[1].Length-h)>EPS or abs(edges[2].Length-w)>EPS:
        raise ValueError('Choose a non-square rectangle • اختار مستطيل غير مربع')
    x=edges[3].tangentAt(edges[3].FirstParameter)
    if abs(x.dot(edges[0].tangentAt(edges[0].FirstParameter)))*w>EPS:
        raise ValueError('Rectangle is skewed • الجوانب مش متعامدة')
    z=face.normalAt(0,0)
    # Stable orientation when a linked parent rotates in the assembly.
    local=obj.Shape.Placement.inverse().Rotation.multVec(x)
    if next(c for c in local if abs(c)>1e-5)<0:x=-x
    center=sum((v.Point for v in wire.Vertexes),V())/4
    return A.Placement(center,A.Rotation(x,z.cross(x),z,'ZXY')),w,h

def openings(obj,key):
    face=obj.Shape.getElement(key)
    for wire in face.Wires:
        if wire.isSame(face.OuterWire):continue
        try:frame,w,h=rectangle(obj,face,wire)
        except ValueError:continue
        yield wire,frame,w,h

def rim_name(obj,wire):
    edge=wire.Edges[0]
    return next('Edge%d'%i for i,e in enumerate(obj.Shape.Edges,1) if e.isSame(edge))

def solve(tip,slot,rim,move_slot=True,flip=False,offset=0.,minimum=0.,press=0.):
    a,ak=tip
    b,bk=slot
    mobile=b if move_slot else a
    if a==b or a.Document!=b.Document or any('Invalid' in o.State or len(o.Shape.Solids)!=1 for o in (a,b)):
        raise ValueError('Choose two single solids • اختار جسمين منفصلين')
    if getattr(mobile,'AssemblyFixed',False) or F.ours(mobile) or getattr(mobile,'FollowBase',None):
        raise ValueError('Float or release the moving part first • حرّر القطعة المتحركة الأول')
    end=a.Shape.getElement(ak)
    if len(end.Wires)!=1:raise ValueError('Choose the flat tab tip • اختار نهاية اللسان')
    tab,w,h=rectangle(a,end,end.OuterWire)
    edge=b.Shape.getElement(rim)
    match=next((r for r in openings(b,bk) if any(e.isSame(edge) for e in r[0].Edges)),None)
    if match is None:raise ValueError('Opening changed • راجع حافة الفتحة')
    _,hole,width,height=match
    normal=hole.Rotation.multVec(V(0,0,1))
    wall=next((f for f in b.Shape.ancestorsOfType(edge,Part.Face)
               if abs(f.normalAt(0,0).dot(normal))<1e-5),None)
    if not wall:raise ValueError('Choose a straight slot wall')
    depth=max((hole.Base-v.Point).dot(normal) for v in wall.Vertexes)
    if depth<=EPS or offset<=-depth+EPS or offset>=depth:
        raise ValueError('Tab must engage the slot • راجع عمق التعشيق')
    gaps=width-w,height-h
    if min(width,height)<=2*EPS or press<0 or minimum<0 or min(gaps)<minimum-EPS:
        raise ValueError('Insufficient clearance • الخلوص غير كافي  %.4f × %.4f mm'%gaps)
    # Tab end and exit face point outwards together. Positive offset protrudes.
    dest=hole.multiply(A.Placement(V(0,0,offset),A.Rotation(V(0,0,1),180 if flip else 0)))
    shift=dest.multiply(tab.inverse())
    if move_slot:shift=shift.inverse()
    shape=Part.makeCompound([mobile.Shape]).childShapes()[0]
    shape.Placement=shift.multiply(shape.Placement)
    fixed=a if move_slot else b
    exit_frame=shift.multiply(hole) if move_slot else hole
    tongue=a.Shape if move_slot else shape
    witness=exit_frame.multVec(V(0,0,(min(0.,offset)-depth)/2))
    if not tongue.Solids[0].isInside(witness,1e-6,True):
        raise ValueError('Tab misses the slot • اللسان بعيد عن الفتحة')
    common=shape.common(fixed.Shape)
    if common.isNull() or not common.isValid():raise ValueError('Could not verify interference')
    vol=sum(abs(s.Volume) for s in common.Solids)
    reach=0.
    if vol>1e-6:
        # Allow only explicitly bounded side nibs. A shoulder collision,
        # remote overlap or bottomed-out pocket must still fail.
        inv=exit_frame.inverse()
        # A sub-micron fringe caused by rounded SVG vertices can join a
        # side nib to a long sliver. Check the actual interior, not its box.
        core=Part.makeBox(width-2*EPS,height-2*EPS,depth,V(-width/2+EPS,-height/2+EPS,-depth))
        for solid in common.Solids:
            local=solid.copy()
            local.Placement=inv.multiply(local.Placement)
            box=local.optimalBoundingBox()
            if (box.ZMin<-depth-EPS or box.ZMax>EPS or
                    max(-box.YMin,box.YMax)>height/2+EPS or
                    local.common(core).Volume>1e-6):
                raise ValueError('Collision outside side fit • تداخل خارج جانبي اللسان')
            reach=max(reach,max(-box.XMin,box.XMax)-width/2)
        if reach>press+EPS:
            raise ValueError('Side protrusion %.4f mm · %.5f mm³ • بروز جانبي راجع السماحية'%(reach,vol))
    return shape,gaps,vol,reach

def inputs(o):
    refs=F.links(o)
    if not o.MoveSlot:refs.reverse()
    return (*refs,o.Rim[1][0],o.MoveSlot,o.FlipEnd,o.Protrusion,o.MinClearance,o.SideLimit)

class Slot(F.Mate):
    def execute(self,o):
        shape,gaps,volume,reach=solve(*inputs(o))
        o.Shape=shape
        o.Placement=shape.Placement
        o.WidthGap,o.StockGap=gaps
        o.Interference=volume
        o.SideReach=reach

def apply(tip,slot,rim,move_slot=True,flip=False,offset=0.,minimum=0.,press=0.,edit=None):
    base,part=(tip,slot) if move_slot else (slot,tip)
    doc=base[0].Document
    if edit:
        if not ours(edit) or [r[0] for r in F.links(edit)]!=[base[0],part[0]]:
            raise ValueError('Keep the original pair • احتفظ بنفس القطعتين')
    elif any(F.ours(o) and (o.MatePart[0] in (base[0],part[0]) or o.MateBase[0]==part[0]) for o in doc.Objects):
        raise ValueError('Use mounted result or free moving part • راجع علاقات التركيب')
    with M.transaction(doc,'Slot mate'):
        o=edit
        if not o:
            o=doc.addObject('Part::FeaturePython','SlotMate')
            o.Proxy=Slot()
            o.Label='Slot · '+part[0].Label
            for name in ('MateBase','MatePart','Rim'):o.addProperty('App::PropertyLinkSub',name,'Mate')
            for name in ('MoveSlot','FlipEnd'):o.addProperty('App::PropertyBool',name,'Mate')
            for name in ('Protrusion','MinClearance','WidthGap','StockGap','Interference','SideLimit','SideReach'):
                o.addProperty('App::PropertyFloat',name,'Mate')
                if name in ('WidthGap','StockGap','Interference','SideReach'):o.setEditorMode(name,1)
        o.MateBase=base
        o.MatePart=part
        o.Rim=(slot[0],rim)
        o.MoveSlot=move_slot
        o.FlipEnd=flip
        o.Protrusion=offset
        o.MinClearance=minimum
        o.SideLimit=press
        doc.recompute()
        if 'Invalid' in o.State or o.Shape.isNull():raise ValueError(o.getStatusString())
    return o
