"""Embedded, editable decorative paths in the coordinate frame of a flat face."""
import FreeCAD as A, Part
import json, math
import face_ops, model as M
V=A.Vector

def ours(o):return isinstance(getattr(o,'Proxy',None),Decor)
def support(target,sub):
    face=target.Shape.getElement(sub)
    if not isinstance(face.Surface,Part.Plane):raise ValueError('Select a flat face • اختار وجه مستوٍ')
    frame=face_ops.frame(face)
    local=face.copy()
    local.Placement=frame.inverse().multiply(local.Placement)
    frame.Base=frame.multVec(local.BoundBox.Center)
    return face,frame

def paths(data):
    x,y=data['x'],data['y']
    a=math.radians(data['angle'])
    c,s=math.cos(a),math.sin(a)
    for row in data['paths']:
        if row['op']=='Skip':continue
        pts=[]
        for u,v in row['points']:
            u*=data['width'];v*=data['height']
            pts.append((x+c*u-s*v,y+s*u+c*v))
        yield row['op'],pts

def build(target,sub,data):
    from shapely.geometry import Polygon,LineString
    from shapely.ops import unary_union
    face,frame=support(target,sub)
    if (frame.Rotation.multVec(V(0,0,1))-V(*data['normal'])).Length>1e-5:
        raise ValueError('Support face changed • وجه اللوح اتغير')
    old=target.Shape
    if min(data['width'],data['height'],data['depth'],data['stroke'])<=0:raise ValueError('Positive dimensions required')
    cuts=[];marks=[]
    for op,pts in paths(data):
        if op=='Cut':
            if pts[0]!=pts[-1]:raise ValueError('Open path cannot cut • اختار مسار مغلق للقص')
            poly=Polygon(pts)
            if not poly.is_valid or poly.area<1e-7:raise ValueError('Invalid contour • راجع تقاطعات القص')
            cuts.append(poly)
        elif op=='Engrave':marks.append(LineString(pts).buffer(data['stroke']/2,quad_segs=3,join_style=2))
        else:raise ValueError('Unknown path operation')
    if not cuts and not marks:raise ValueError('Choose paths • اختار مسارات')
    cut=unary_union(cuts)
    mark=unary_union(marks)
    if sum(p.area for p in cuts)-cut.area>1e-6 or cut.intersects(mark):
        raise ValueError('Overlapping operations • راجع تداخل القص والنقش')
    def wire(ring):
        return Part.makePolygon([frame.multVec(V(x,y,0)) for x,y in ring.coords])
    shape=old
    for region,depth in [(cut,old.BoundBox.DiagonalLength+1),(mark,data['depth'])]:
        if region.is_empty:continue
        faces=[]
        for poly in (region.geoms if region.geom_type=='MultiPolygon' else [region]):
            wires=[wire(r) for r in [poly.exterior,*poly.interiors]]
            faces.append(Part.makeFace(wires,'Part::FaceMakerBullseye'))
        profile=Part.makeCompound(faces)
        if abs(profile.common(face).Area-region.area)>max(1e-5,region.area*1e-7):
            raise ValueError('Outside the selected face • الزخرفة خارج الوجه أو فوق فتحة')
        tool=profile.extrude(frame.Rotation.multVec(V(0,0,-depth)))
        previous=shape.Volume
        shape=shape.cut(tool)
        if not shape.isValid() or len(shape.Solids)!=1 or previous-shape.Volume<1e-7:
            raise ValueError('Invalid result • راجع المقاس والموضع')
        if region is mark:
            if abs(previous-shape.Volume-region.area*depth)>max(1e-5,region.area*depth*1e-6) or not any(
                abs(frame.inverse().multVec(v.Point).z+depth)<1e-6 for v in shape.Vertexes):
                raise ValueError('Check engraving depth • راجع عمق النقش')
            deeper=profile.extrude(frame.Rotation.multVec(V(0,0,-depth-.001)))
            if old.common(deeper).Volume<region.area*(depth+.0005):
                raise ValueError('Engraving breaks through • قلّل عمق النقش')
    return shape

class Decor:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        target,names=o.ArtFace
        cached=getattr(self,'pending',None)
        self.pending=None
        o.Shape=cached if cached is not None else build(target,names[0],json.loads(o.Design))

def apply(target,sub,data,edit=None,preview=None):
    d=target.Document
    result=preview if preview is not None else build(target,sub,data)
    with M.transaction(d,'Artwork'):
        o=edit
        if not o:
            o=d.addObject('Part::FeaturePython','Artwork')
            o.addProperty('App::PropertyLinkSub','ArtFace','Artwork')
            o.addProperty('App::PropertyString','Design','Artwork')
            o.ArtFace=(target,[sub])
            o.Proxy=Decor()
            target.Visibility=False
        o.Design=json.dumps(data,ensure_ascii=False,allow_nan=False)
        o.Proxy.pending=result
        try:d.recompute()
        finally:o.Proxy.pending=None
        if 'Invalid' in o.State or o.Shape.isNull():raise ValueError(o.getStatusString())
    return o

def export_face(o,path):
    from Core import vector_art
    import ezdxf
    if 'Invalid' in o.State:raise ValueError('Invalid artwork')
    target,names=o.ArtFace
    face,frame=support(target,names[0])
    inv=frame.inverse()
    doc=ezdxf.new('R2010',units=4)
    doc.header['$INSUNITS']=4
    ms=doc.modelspace()
    for name,color in [('CUT_INNER',1),('CUT_OUTER',3),('ENGRAVE',5)]:
        doc.layers.add(name,color=color)
    def add(pts,closed,layer):
        if closed and math.dist(pts[0],pts[-1])<1e-5:pts=pts[:-1]
        ms.add_lwpolyline(pts,close=closed,dxfattribs={'layer':layer})
    for op,pts in paths(json.loads(o.Design)):
        add(pts,pts[0]==pts[-1],'CUT_INNER' if op=='Cut' else 'ENGRAVE')
    for wire in face.Wires:
        pts=[tuple(inv.multVec(p))[:2] for p in wire.discretize(Deflection=.025)]
        add(pts,True,'CUT_OUTER' if wire.isSame(face.OuterWire) else 'CUT_INNER')
    doc.saveas(str(path))
