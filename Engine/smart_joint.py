"""Associative tab and slot. Dimensions are nominal mm, clearance is total."""
import math
import FreeCAD as A
import Part
import model as M

EPS=1e-6
DEFAULTS=dict(Count=3,Width=10.,Depth=0.,StartMargin=0.,EndMargin=0.,
              Clearance=0.,ToolDiameter=0.,FollowFace=True,Reverse=False,Suppressed=False,
              Fastener=0,Bore=3.2,NutWidth=5.7,NutDepth=2.6,Skipped=())
FITS={'Nominal':0.,'Loose':.2,'Press':-.05}

def require(condition,message):
    if not condition:raise ValueError(message)

def ours(o):
    return isinstance(getattr(o,'Proxy',None),(Joint,Result))

def master(o):
    return getattr(o,'JointSource',o)

def refs(o):
    return [(x[0],x[1][0]) for x in (o.TabEdge,o.SlotFace)]

def settings(o):
    return {k:getattr(o,k,v) for k,v in DEFAULTS.items()}

def planar(face):
    return isinstance(face.Surface,Part.Plane)

def straight(edge):
    return isinstance(edge.Curve,Part.Line)

def contacts(objects):
    """Suggest long donor edges on contacting planar receivers. Preview still validates every cut."""
    rows=[]
    for obj in objects:
        shape=obj.Shape
        if len(shape.Solids)!=1:continue
        faces=[]
        for i,face in enumerate(shape.Faces,1):
            if planar(face):
                faces.append((i,face,face.normalAt(0,0),face.CenterOfMass,face.Area))
        rows.append((obj,shape,shape.BoundBox,faces))
    for donor,a,box,ends in rows:
        # Exact rotations can leave a sub-micron gap between the bounding boxes.
        candidates=[(base,faces) for base,_,other,faces in rows if base!=donor and
                    all(getattr(box,k+'Max')+EPS>=getattr(other,k+'Min') and
                        getattr(other,k+'Max')+EPS>=getattr(box,k+'Min') for k in 'XYZ')]
        if not candidates:continue
        edges=a.Edges
        for _,end,n,centre,area in ends:
            longest=max((e for e in end.Edges if straight(e)),key=lambda e:e.Length,default=None)
            if not longest or longest.Length**2<area*1.5:continue
            for base,faces in candidates:
                for j,face,normal,point,size in faces:
                    if size<area-EPS or n.dot(normal)>-1+EPS:continue
                    if abs((centre-point).dot(n))>EPS:continue
                    if abs(end.common(face).Area-area)>EPS:continue
                    index=next(k for k,e in enumerate(edges,1) if e.isSame(longest))
                    yield (donor,'Edge'+str(index)),(base,'Face'+str(j))

def frame(edge,contact,z,side):
    """Map distance on the tab centreline and transverse offset to the end face."""
    if straight(edge):
        p,q=edge.valueAt(edge.FirstParameter),edge.valueAt(edge.LastParameter)
        x=(q-p)/edge.Length
        y=z.cross(x)
        if (contact.CenterOfMass-p).dot(y)<0:y=-y
        t=max((v.Point-p).dot(y) for v in contact.Vertexes)
        require(t>EPS and t<=edge.Length,'Select a long edge • اختار الضلع الطويل')
        normal=side.normalAt(0,0)
        require(planar(side) and abs(normal.dot(y))>.1,'Select straight panel stock')
        slope=-normal.dot(z)/normal.dot(y)
        def block(a,b,c,d,h,shift=0.):
            points=[p+x*u+y*v for u,v in ((a,c),(b,c),(b,d),(a,d))]
            return Part.Face(Part.makePolygon(points+[points[0]])).extrude(z*h+y*shift)
        return edge.Length,t,block,slope,(p,x,y)
    require(isinstance(edge.Curve,Part.Circle),'Straight or circular edge required')
    center=edge.Curve.Center
    radii={round(e.Curve.Radius,8) for e in contact.Edges
        if isinstance(e.Curve,Part.Circle) and (e.Curve.Center-center).Length<EPS}
    require(len(radii)==2,'Select an annular end • اختار طرف حلقي')
    r,R=sorted(radii)
    mid=(r+R)/2
    x=(edge.valueAt(edge.FirstParameter)-center)/edge.Curve.Radius
    y=edge.tangentAt(edge.FirstParameter)
    if y.dot(edge.valueAt(edge.FirstParameter+.001)-center)<0:y=-y
    def sector(a,b,c,d,h,shift=0.):
        require(r+c>EPS and (b-a)/mid<2*math.pi-EPS,'Invalid arc span')
        def pt(u,v):
            return center+(x*math.cos(u/mid)+y*math.sin(u/mid))*(r+v)
        def arc(u,v,w):
            return Part.Arc(pt(u,w),pt((u+v)/2,w),pt(v,w)).toShape()
        wire=Part.Wire([arc(a,b,c),Part.makeLine(pt(b,c),pt(b,d)),
                         arc(b,a,d),Part.makeLine(pt(a,d),pt(a,c))])
        return Part.Face(wire).extrude(z*h)
    return mid*(edge.LastParameter-edge.FirstParameter),R-r,sector,0.,None

def wedge(axes,z,u,t,h,gap):
    """Tapered key passes across a projecting tenon, its flat edge bears on the plate."""
    p,x,y=axes
    origin=p+x*(u-t/2)+z*h
    points=[origin+y*(a*t)+z*(b*t) for a,b in ((-2,0),(3,0),(3,1.05),(-2,1.8))]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude(x*t)

def captive(axes,z,block,mid,t,h,pitch,width,params):
    p,x,y=axes
    bore,nut,depth=(params[k] for k in ('Bore','NutWidth','NutDepth'))
    require(0<bore<nut<pitch-width and depth>0 and bore+width+max(0,params['Clearance'])<pitch,
            'Leave space between tabs for the nut • سيب مسافة للصامولة')
    shaft=block(mid-bore/2,mid+bore/2,0,t,-(2*t+depth))
    pocket=block(mid-nut/2,mid+nut/2,0,t,-depth)
    pocket.translate(-z*t)
    return shaft.fuse(pocket).removeSplitter(),Part.makeCylinder(bore/2,h,p+x*mid+y*(t/2),z)

def seating(tab,slot,params):
    donor,key=tab
    base,fkey=slot
    if params['Suppressed']:return A.Vector()
    face=base.Shape.getElement(fkey)
    normal=face.normalAt(0,0)
    distance=(face.CenterOfMass-donor.Shape.getElement(key).CenterOfMass).dot(normal)
    if abs(distance)<EPS:return A.Vector()
    require(params.get('FollowFace',True),'Enable Follow face or seat the edge first • فعّل تتبع الوجه')
    require(not (getattr(donor,'AssemblyFixed',False) or getattr(donor,'MatePart',None)
                 or getattr(donor,'JointSource',None)),
            'Adjust the existing mate or fixed panel first • عدّل التركيب أو التثبيت الأول')
    return normal*distance

def inclined(a,edge,z,params):
    """Extend the square end and cut its swept envelope through the receiver."""
    faces=a.ancestorsOfType(edge,Part.Face)
    require(straight(edge) and len(faces)==2 and all(planar(f) for f in faces),
            'Choose a straight edge on rectangular stock')
    p=edge.valueAt(edge.FirstParameter)
    x=(edge.valueAt(edge.LastParameter)-p)/edge.Length
    require(abs(x.dot(z))<EPS and max((v.Point-p).dot(z) for v in a.Vertexes)<EPS,
            'Pick the lowest parallel edge • اختار الحافة السفلية الموازية للوجه')
    end,side=sorted(faces,key=lambda f:f.Area)
    d,v=end.normalAt(0,0),-side.normalAt(0,0)
    k,r=d.dot(z),v.dot(z)
    require(k>.1 and r<0 and abs(d.dot(v))<EPS,'Check panel angle and end face')
    require(not any(params[s] for s in ('ToolDiameter','Fastener','Depth')),
            'Tilted end needs Auto depth without relief or fasteners • اختار عمق تلقائي بدون مثبتات')
    t=max((q.Point-p).dot(v) for q in end.Vertexes)
    require(EPS<t<edge.Length,'Choose the long edge')
    y=(v-z*r)/k
    def section(left,right,lo,hi,axis):
        pts=[p+x*i+axis*j for i,j in ((left,lo),(right,lo),(right,hi),(left,hi))]
        return Part.Face(Part.makePolygon(pts+[pts[0]]))
    def tongue(left,right,h):
        foot=section(left,right,0,t,v)
        require(abs(foot.common(end).Area-foot.Area)<EPS,'Tab outside panel end')
        return foot.extrude(d*((h-t*r)/k))
    def block(left,right,lo,hi,h):
        return section(left,right,lo,hi,y).extrude(z*h)
    return edge.Length,t/k,block,d.dot(y)/k,None,tongue

def dovetail(axes,z,left,right,t,depth,gap):
    p,x,y=axes
    # 1:6 flare per side, inserted normal to the common sheet.
    delta=depth/6
    points=[p+x*u+z*h for u,h in ((left-gap/2,0),(right+gap/2,0),
            (right+gap/2+delta,depth),(left-gap/2-delta,depth))]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude(y*t)

def build(tab,slot,params,handles=None):
    donor,key=tab
    base,facekey=slot
    a,b=donor.Shape,base.Shape
    require(donor!=base and all(len(s.Solids)==1 and s.isValid() for s in (a,b)),
            'Select two separate solids • اختار جسمين منفصلين')
    if params['Suppressed']:return a.Solids[0],b.Solids[0]
    edge=a.getElement(key)
    face=b.getElement(facekey)
    require(planar(face),'Select a flat receiver • اختار وجه مستوٍ')
    z=-face.normalAt(0,0)
    delta=seating(tab,slot,params)
    if delta.Length:
        a=Part.makeCompound([a]).childShapes()[0]
        a.translate(delta)
        edge=a.getElement(key)
    contact=next((f for f in a.ancestorsOfType(edge,Part.Face)
                  if planar(f) and f.normalAt(0,0).dot(z)>1-EPS),None)
    require(a.common(b).Volume<EPS,'Bodies overlap • الأجسام متداخلة')
    if contact:
        side=next(f for f in a.ancestorsOfType(edge,Part.Face) if not f.isSame(contact))
        length,t,block,slope,axes=frame(edge,contact,z,side)
    else:
        length,t,block,slope,axes,tilted=inclined(a,edge,z,params)
    depths=[(f.CenterOfMass-face.CenterOfMass).dot(z) for f in b.Faces
            if planar(f) and f.normalAt(0,0).dot(z)>1-EPS]
    stock=max(depths,default=0.)
    n,w,h=params['Count'],params['Width'],params['Depth'] or stock
    gap,diam=params['Clearance'],params['ToolDiameter']
    start,end=params['StartMargin'],params['EndMargin']
    if params['Reverse']:start,end=end,start
    require(1<=n<=100 and min(start,end,diam)>=0 and min(w,h,t+gap,w+gap)>EPS
            and h<=stock+EPS,'Check width, depth and fit • راجع عرض وعمق اللسان والخلوص')
    pitch=(length-start-end)/n
    mode=params['Fastener']
    require(mode in range(6),'Unknown joint profile')
    if mode in (3,4,5):
        require(contact and axes and abs(slope)<EPS and not diam,'Select square stock without relief')
    if mode==3:
        w=pitch/2
        require(abs(stock-h)<EPS,'Finger joints require through depth')
    if mode==4:
        require(params['Depth']>0 and h<stock-EPS and pitch>w+h/3+max(0,gap)+EPS,
                'Set dovetail depth and reduce width or count')
        p,x,y=axes
        extents=[(v.Point-p).dot(y) for v in b.Vertexes]
        require(abs(min(extents))<EPS and abs(max(extents)-t)<EPS,
                'Use coplanar boards of equal thickness')
    if mode==5:require(0<h<stock-EPS,'Set a blind mortise depth below stock thickness')
    require(pitch>w+max(0,gap)+diam+EPS,'Reduce count or width • قلل العدد أو العرض')
    require(not diam or (straight(edge) and diam<=min(w+gap,t+gap)),
            'Use a smaller cutter on straight tabs only')
    if mode in (1,2):
        require(axes and abs(slope)<EPS and abs(stock-h)<EPS and not diam,
                'Fasteners need straight square stock, through depth and no relief')
        require(mode==1 and n%2==0 or mode==2 and w>t+max(0,gap) and gap>=0,
                'Nut: even tab count. Wedge: width above stock, nonnegative gap.')
    shift=slope*h
    tabs,slots,keys=[],[],[]
    skipped=set(params.get('Skipped',()))
    require(skipped < set(range(n)),'Keep at least one tab • احتفظ بلسان واحد على الأقل')
    for i in range(n):
        u=start+pitch*(i+.5)
        left,right=u-w/2,u+w/2
        tongue=block(left,right,0,t,h,shift) if contact else tilted(left,right,h)
        if mode==4:tongue=dovetail(axes,z,left,right,t,h,0)
        if handles is not None:handles.append(tongue.CenterOfMass)
        if i in skipped:continue
        if contact:
            footprint=next(f for f in tongue.Faces if planar(f) and
                           abs((f.CenterOfMass-face.CenterOfMass).dot(z))<EPS and
                           abs(f.normalAt(0,0).dot(z))>1-EPS)
            require(abs(footprint.common(contact).Area-footprint.Area)<EPS,
                    'Tab off edge • اللسان خارج منطقة التلامس')
        tabs.append(tongue)
        tool=block(left-gap/2,right+gap/2,min(0,shift)-gap/2,t+max(0,shift)+gap/2,h)
        if mode==4:tool=dovetail(axes,z,left,right,t,h,gap)
        if mode==3:
            # Limit relief to material on the sides of an outside corner.
            p,x,y=axes
            extents=[(v.Point-p).dot(y) for v in b.Vertexes]
            tool=block(left-gap/2,right+gap/2,max(min(extents),-gap/2),min(max(extents),t+gap/2),h)
        if diam:
            corners=[v.Point for v in tool.Vertexes if abs((v.Point-face.CenterOfMass).dot(z))<EPS]
            relief=[Part.makeCylinder(diam/2,h,p,z) for p in corners]
            tool=tool.multiFuse(relief).removeSplitter()
        slots.append(tool)
    add=Part.makeCompound(tabs)
    if mode==1:
        shaft,bore=captive(axes,z,block,start+n*pitch/2,t,h,pitch,w,params)
        require(abs(a.common(shaft).Volume-shaft.Volume)<EPS,'Nut pocket outside stock')
        a=a.cut(shaft)
        slots.append(bore)
    cut=Part.makeCompound(slots)
    if contact:require(abs(b.common(add).Volume-add.Volume)<EPS,'Tab outside receiver • اللسان خارج اللوح')
    if mode==2:
        projections=[]
        for i in range(n):
            if i in skipped:continue
            u=start+pitch*(i+.5)
            window=block(u-(t+gap)/2,u+(t+gap)/2,0,t,1.5*t)
            window.translate(z*h)
            projections.append(block(u-w/2,u+w/2,0,t,h+2.5*t).cut(window))
            keys.append(wedge(axes,z,u,t,h,gap))
        add=Part.makeCompound(projections)
        require(abs(b.common(add).Volume-sum(s.Volume for s in tabs))<EPS,
                'Wedges require a free back face')
    out=a.fuse(add).removeSplitter(),b.cut(cut).removeSplitter()
    for shape in out:
        require(len(shape.Solids)==1 and shape.isValid(),'Disconnected joint • الوصلة فصلت قطعة')
    require(abs(b.Volume-out[1].Volume-cut.Volume)<EPS,'Slot crosses boundary or opening • الفتحة خارج اللوح أو متداخلة')
    if not contact and gap>=0:
        require(out[0].common(out[1]).Volume<EPS,'Inclined tab interference')
    if keys:
        require(all(k.isValid() and all(k.common(s).Volume<EPS for s in out) for k in keys),
                'Key collision • تداخل المفتاح')
    return tuple(s.Solids[0] for s in out)+tuple(keys)

class Joint:
    def execute(self,o):
        o.Shape=Part.makeCompound(build(*refs(o),settings(o)))

class Result:
    def execute(self,o):
        solids=o.JointSource.Shape.Solids
        if o.Side==2:
            o.Shape=Part.makeCompound(solids[2:]) if len(solids)>2 else Part.Shape()
        else:o.Shape=solids[o.Side]

def _store(tab,slot,params,edit=None):
    d=tab[0].Document
    o=edit or d.addObject('Part::FeaturePython','SmartJoint')
    if not edit:
        o.Proxy=Joint()
        o.Visibility=False
        for k in ('TabEdge','SlotFace'):o.addProperty('App::PropertyLinkSub',k,'Sources')
        for k,v in DEFAULTS.items():
            typ={int:'Integer',float:'Float',bool:'Bool',tuple:'IntegerList'}[type(v)]
            o.addProperty('App::Property'+typ,k,'Joint')
        labels=['TabResult','SlotResult']
        if params.get('Fastener')==2:labels.append('WedgeKeys')
        for i,label in enumerate(labels):
            obj=d.addObject('Part::FeaturePython',label)
            obj.addProperty('App::PropertyLink','JointSource','Sources').JointSource=o
            obj.addProperty('App::PropertyInteger','Side','Sources').Side=i
            obj.Proxy=Result()
    if edit:
        require((o.Fastener==2)==(params.get('Fastener',o.Fastener)==2),'Create a new joint to change key ownership')
    if not hasattr(o,'Skipped'):o.addProperty('App::PropertyIntegerList','Skipped','Joint')
    if not hasattr(o,'FollowFace'):
        o.addProperty('App::PropertyBool','FollowFace','Joint')
        o.FollowFace=True
    o.TabEdge,o.SlotFace=tab,slot
    for k,v in params.items():setattr(o,k,v)
    return o

def apply(tab,slot,params,edit=None):
    with M.transaction(tab[0].Document,'Smart Joinery'):
        return _store(tab,slot,params,edit)

def receiver_ref(original,current):
    obj,key=original
    if obj is current:return original
    face=obj.Shape.getElement(key)
    normal=face.normalAt(0,0)
    matches=[]
    for j,f in enumerate(current.Shape.Faces,1):
        if (planar(f) and f.normalAt(0,0).dot(normal)>1-EPS and
            abs(normal.dot(f.CenterOfMass-face.CenterOfMass))<EPS and face.common(f).Area>EPS):
            matches.append('Face'+str(j))
    require(len(matches)==1,'Receiver face changed · review the contacts individually')
    return current,matches[0]

def batch(pairs,params,commit=False):
    """Multiple independent donors on one receiver. Rebind after each cut."""
    from types import SimpleNamespace
    from contextlib import nullcontext
    require(pairs and params.get('Fastener',0) in (0,3),'Choose tab or finger joints')
    receiver=pairs[0][1][0]
    require(all(slot[0]==receiver and tab[0]!=receiver for tab,slot in pairs),
            'Choose one common receiver • اختر لوح استقبال واحدًا')
    require(len({tab[0].Name for tab,_ in pairs})==len(pairs),
            'Choose one edge per donor • اختر حافة واحدة لكل لوح')
    d=receiver.Document
    shapes=[]
    current=receiver
    with M.transaction(d,'Batch joinery') if commit else nullcontext():
        for tab,slot in pairs:
            target=receiver_ref(slot,current)
            if commit:
                joint=_store(tab,target,params)
                d.recompute()
                require('Invalid' not in joint.State,joint.getStatusString())
                current=next(o for o in joint.InList if getattr(o,'Side',None)==1)
                require('Invalid' not in current.State,'Invalid receiver')
            else:
                donor,plate=build(tab,target,params)
                shapes.append(donor)
                current=SimpleNamespace(Shape=plate)
        return joint if commit else shapes+[current.Shape]
