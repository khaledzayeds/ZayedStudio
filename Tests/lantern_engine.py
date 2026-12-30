"""Build the hanging lantern sample on the bundled Part kernel."""
import FreeCAD as A
import Part
from pathlib import Path
from itertools import combinations
import lantern_parts as L

V=A.Vector


def area(p):
    return sum(x*v-y*u for (x,y),(u,v) in zip(p,p[1:]+p[:1]))/2


def build(profiles):
    wires=[]
    for i,p in enumerate(profiles):
        points=[V(x,y,0) for x,y in p]
        if (area(p)<0) != (i>0):
            points.reverse()
        wires.append(Part.makePolygon(points+[points[0]]))
    face=Part.Face(wires)
    assert face.isValid() and len(face.Wires)==len(profiles)
    solid=face.extrude(V(0,0,L.T))
    assert solid.isValid() and len(solid.Solids)==1
    return solid


def export(path,loops):
    content=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS','70','4',
             '0','ENDSEC','0','SECTION','2','ENTITIES']
    for p in loops:
        content.extend(['0','LWPOLYLINE','100','AcDbEntity','8','CUT','100','AcDbPolyline','90',str(len(p)),'70','1'])
        for x,y in p:
            content.extend(['10',f'{x:.6f}','20',f'{y:.6f}'])
    path.with_suffix('.dxf').write_text('\n'.join(content+['0','ENDSEC','0','EOF'])+'\n',encoding='ascii')
    w,h=L.SHEET
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
         '<g fill="none" stroke="black" stroke-width="0.08">']
    for p in loops:
        coords=' '.join(f'{x:.6f},{h-y:.6f}' for x,y in p)
        svg.append(f'<polygon points="{coords}"/>')
    path.with_suffix('.svg').write_text('\n'.join(svg+['</g></svg>']),encoding='utf8')


def run(folder):
    path=Path(folder)/'Hilal'
    d=A.newDocument('Hilal')
    turns={'XY':A.Rotation(),'XZ':A.Rotation(V(1,0,0),90),'YZ':A.Rotation(V(1,1,1),120)}
    loops=[]
    boxes=[]
    cache={}
    for name,profiles,origin,plane,(dx,dy),rotate in L.parts():
        print('Build',name,flush=True)
        key=str(profiles)
        if key not in cache:
            cache[key]=build(profiles)
        obj=d.addObject('Part::Feature','LaserPart')
        obj.Label=name
        obj.addProperty('App::PropertyString','LaserStock').LaserStock='Birch'
        obj.Shape=cache[key]
        obj.Placement=A.Placement(V(*origin),turns[plane])
        packed=[[(dx-y,dy+x) if rotate else (dx+x,dy+y) for x,y in p] for p in profiles]
        xs,ys=zip(*packed[0])
        a,b,c,e=min(xs),min(ys),max(xs),max(ys)
        assert 0<a<c<L.SHEET[0] and 0<b<e<L.SHEET[1],name
        assert all(c<x or a>u or e<y or b>v for x,y,u,v in boxes),name
        boxes.append((a,b,c,e))
        loops.extend(packed[1:]+packed[:1])
    d.recompute()
    path=path.with_suffix('.FCStd')
    d.saveAs(str(path))
    A.closeDocument(d.Name)
    d=A.openDocument(str(path))
    assert len(d.Objects)==11
    for a,b in combinations(d.Objects,2):
        if a.Shape.BoundBox.intersect(b.Shape.BoundBox):
            overlap=a.Shape.common(b.Shape).Volume
            assert overlap<1e-5,(a.Label,b.Label,overlap)
    print('No interference',len(loops),'loops',flush=True)
    export(path,loops)
    step=str(path.with_suffix('.step'))
    Part.export(d.Objects,step)
    check=Part.read(step)
    assert len(check.Solids)==11 and check.isValid()
    print('PASS END',check.BoundBox)
    A.closeDocument(d.Name)


if __name__=='__main__':
    run(Path(__file__).parent)
