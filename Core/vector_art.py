"""Read linework without executing SVG scripts or following external resources."""
import io, math, sys, re
from pathlib import Path
DEPS=Path(__file__).resolve().parents[1]/'P1'/'vector_deps'
if str(DEPS) not in sys.path:sys.path.append(str(DEPS))

def svg(path,keep_curves=False):
    import svgelements as se
    from defusedxml import ElementTree as ET
    raw=path.read_bytes()
    root=ET.fromstring(raw)
    import xml.etree.ElementTree as xml
    for node in root.iter():
        tag=node.tag.split('}')[-1]
        if tag=='g' and node.get('id','').lower() in ('engrave','score','cut'):
            for child in node.iter():
                if child is not node and child.tag.split('}')[-1] in ('path','polyline','polygon','line','circle','ellipse','rect'):
                    child.set('data-studio-layer',node.get('id'))
        if tag in ('text','image','script','foreignObject','use','clipPath','mask','pattern','filter'):
            raise ValueError('Convert text and effects to curves first • حوّل النصوص والتأثيرات لمنحنيات في كوريل')
        # Convert physical lengths exactly before the SVG library rounds mm to inches.
        for key in ('width','height','x','y','cx','cy','r','rx','ry','x1','x2','y1','y2'):
            match=re.fullmatch(r'([0-9.+eE-]+)(mm|cm|in|pt|pc)',node.get(key,'').strip())
            if match:
                factor={'mm':96/25.4,'cm':96/2.54,'in':96,'pt':96/72,'pc':16}[match[2]]
                node.set(key,str(float(match[1])*factor))
    doc=se.SVG.parse(io.BytesIO(xml.tostring(root)),ppi=96,on_error='raise')
    unit=25.4/96
    for e in doc.elements():
        if not isinstance(e,se.Shape):continue
        p=se.Path(e)
        p.reify()
        color=str(e.stroke) if str(e.stroke)!='None' else str(e.fill)
        layer=e.values.get('data-studio-layer','')
        label=(str(layer or e.id or '')+' '+color).strip()[:80]
        for section in p.as_subpaths():
            points=[]
            segments=[]
            for seg in section:
                def xy(q):return float(q.x*unit),float(-q.y*unit)
                if isinstance(seg,(se.Move,se.Line,se.Close,se.QuadraticBezier,se.CubicBezier)):
                    end=xy(seg.end)
                    if isinstance(seg,se.Move):
                        points.append(end)
                        continue
                    if not points:points.append(xy(seg.start))
                    start=points[-1]
                    if isinstance(seg,se.CubicBezier):
                        b,c=xy(seg.control1),xy(seg.control2)
                    elif isinstance(seg,se.QuadraticBezier):
                        q=xy(seg.control)
                        b,c=[tuple((a+2*t)/3 for a,t in zip(p,q)) for p in (start,end)]
                    else:
                        if end!=start:
                            points.append(end)
                            if keep_curves:segments.append([end])
                        continue
                    if keep_curves:segments.append([b,c,end])
                    # Use polynomial evaluation. svgelements.point() allocates
                    # numerical arrays for each sample, including scalar calls.
                    ax,ay=start
                    bx,by=b
                    cx,cy=c
                    dx,dy=end
                    def at(t):
                        u=1-t
                        return (u*u*u*ax+3*t*u*u*bx+3*u*t*t*cx+t*t*t*dx,
                                u*u*u*ay+3*t*u*u*by+3*u*t*t*cy+t*t*t*dy)
                else:
                    def at(t):return xy(seg.point(t))
                    if not points:points.append(at(0))
                    end=at(1)
                def flatten(a,b,start,end,depth):
                    mid=at((a+b)/2)
                    def error(t):
                        x,y=at(a+(b-a)*t)
                        return math.hypot(x-start[0]*(1-t)-end[0]*t,y-start[1]*(1-t)-end[1]*t)
                    if depth<13 and max(error(.25),error(.5),error(.75))>.035:
                        flatten(a,(a+b)/2,start,mid,depth+1)
                        flatten((a+b)/2,b,mid,end,depth+1)
                    else:points.append(end)
                count=len(points)
                flatten(0,1,points[-1],end,0)
                if keep_curves and not isinstance(seg,(se.CubicBezier,se.QuadraticBezier)):
                    segments.extend([q] for q in points[count:])
            yield (label,points,segments) if keep_curves else (label,points)

def dxf(path,preserve_scores=False):
    import ezdxf
    from ezdxf import units,disassemble
    from ezdxf.path import make_path
    from shapely import line_merge
    from shapely.geometry import MultiLineString
    doc=ezdxf.readfile(path)
    factor=units.conversion_factor(doc.units,units.MM) if doc.units else 1.
    groups={}
    for e in disassemble.recursive_decompose(doc.modelspace()):
        typ=e.dxftype()
        if typ not in ('LINE','ARC','CIRCLE','POLYLINE','LWPOLYLINE','ELLIPSE','SPLINE'):
            raise ValueError('Unsupported DXF entity • حوّل العنصر لمنحنيات '+typ)
        layer=doc.layers.get(e.dxf.layer) if e.dxf.layer in doc.layers else None
        if layer and (layer.is_off() or layer.is_frozen()):continue
        label=e.dxf.layer+' · '+str(e.dxf.color if e.dxf.color!=256 else layer.color if layer else 7)
        pts=[]
        for v in make_path(e).flattening(.035/factor,segments=4):
            if abs(v.z*factor)>1e-5:raise ValueError('2D DXF only • اختار ملف ثنائي الأبعاد')
            pts.append((round(v.x*factor,6),round(v.y*factor,6)))
        if len(pts)<2:continue
        if pts[0]==pts[-1] or (preserve_scores and score_label(label)):yield label,pts
        else:groups.setdefault(label,[]).append(pts)
    for label,lines in groups.items():
        merged=line_merge(MultiLineString(lines))
        chains=list(getattr(merged,'geoms',[merged]))
        if preserve_scores and not any(part.is_closed for part in chains):
            for pts in lines:yield label,pts
        else:
            for part in chains:yield label,list(part.coords)

def score_label(label):
    return bool(re.search(r'(?<![a-z])(engrave|score|نقش|تحزيز)',label.lower()))

def read(filename,keep_curves=False,preserve_scores=False):
    from shapely.geometry import LineString
    path=Path(filename)
    if path.stat().st_size>8_000_000:raise ValueError('Maximum artwork size 8 MB')
    rows=[]
    total=0
    try:
        for label,pts,*extra in (svg(path,keep_curves) if path.suffix.lower()=='.svg' else dxf(path,preserve_scores)):
            if len(pts)<2:continue
            if any(not math.isfinite(x) or abs(x)>1e7 for pt in pts for x in pt):raise ValueError('Check drawing bounds')
            if math.dist(pts[0],pts[-1])<1e-5:pts[-1]=pts[0]
            pts=list(LineString(pts).simplify(.001).coords)
            if len(set(pts))<2:continue
            total+=len(pts)
            if total>25000 or len(rows)>=500:raise ValueError('Simplify artwork • بسّط المسارات قبل الاستيراد')
            closed=pts[0]==pts[-1]
            name=label.lower()
            op='Cut' if closed and ('cut' in name or 'قص' in name) else 'Engrave'
            rows.append(dict(label=label,op=op,points=pts))
            if extra:rows[-1]['segments']=extra[0]
    except ImportError as exc:raise ValueError('Run Setup-Artwork.cmd • شغّل مثبت أدوات الزخارف') from exc
    if not rows:raise ValueError('No paths • مفيش مسارات قابلة للاستيراد')
    pts=[p for row in rows for p in row['points']]
    axes=list(zip(*pts))
    width,height=[max(max(u)-min(u),.001) for u in axes]
    cx,cy=[(min(u)+max(u))/2 for u in axes]
    def normalize(pts):return [((x-cx)/width,(y-cy)/height) for x,y in pts]
    for row in rows:
        row['points']=normalize(row['points'])
        if 'segments' in row:row['segments']=[normalize(seg) for seg in row['segments']]
    return dict(filename=path.name,paths=rows,width=width,height=height,x=0.,y=0.,angle=0.,depth=.3,stroke=.5)
