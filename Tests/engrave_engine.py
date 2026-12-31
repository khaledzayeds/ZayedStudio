"""Reopen a face design and read the nested output with an independent parser."""
import FreeCAD as A,Part
import artwork,flat_parts
from Core import flat_layout as L,vector_art
import ezdxf,math,os
from pathlib import Path
from xml.etree import ElementTree as ET

def design(d):
    plate=d.addObject('Part::Feature','Floor')
    plate.Shape=Part.makeBox(220,80,3)
    sub=next(f'Face{i}' for i,f in enumerate(plate.Shape.Faces,1) if f.normalAt(0,0).z>.99)
    data=dict(filename='Sample.svg',width=100,height=20,x=-90,y=-10,normal=[0,0,1],angle=0,depth=.25,stroke=.15,
              paths=[dict(op='Engrave',points=[[i/100,0],[i/100,1]]) for i in range(187)])
    return plate,sub,data

def run():
    d=A.newDocument()
    plate,sub,data=design(d)
    # 11 copies of each of two genuine decorated plates. Keep all 187
    # scores associated through the extractor, packer and DXF reader.
    batch=[]
    for count in (8,9):
        base,face,art=design(d)
        art['paths']=art['paths'][:count]
        feature=artwork.apply(base,face,art)
        batch.extend(flat_parts.extract([feature],3)*11)
    packed=L.pack(batch,1200,800,3)
    output=Path(__file__).with_suffix('.dxf')
    L.write(output,packed,1200,800)
    entities=list(ezdxf.readfile(output).modelspace())
    assert len(packed)==22
    assert sum(e.dxf.layer=='ENGRAVE' and not e.closed for e in entities)==187
    assert sum(e.dxf.layer=='CUT' and e.closed for e in entities)==22
    # Keep the default suite fast. Exercise dense engraving in the sheet writer
    # independently of the expensive solid preview of each buffered stroke.
    strokes=list(data['paths'])
    if not os.getenv('STUDIO_DENSE_PREVIEW'):data['paths']=strokes[:3]
    obj=artwork.apply(plate,sub,data)
    assert len(flat_parts.extract([obj],3)[0][1].marks)==len(data['paths'])
    data['paths']+=[dict(op='Cut',points=[[0,1.3],[.1,1.3],[.1,1.6],[0,1.6],[0,1.3]]),
                    dict(op='Engrave',points=[[0,-1],[.1,-1],[.1,-.7],[0,-1]]),
                    dict(op='Skip',points=[[0,0],[.2,.3]])]
    artwork.apply(plate,sub,data,obj)
    name=obj.Name
    path=Path(__file__).with_suffix('.FCStd')
    d.saveAs(str(path))
    A.closeDocument(d.Name)
    d=A.openDocument(str(path))
    obj=d.getObject(name)
    try:flat_parts.extract([obj],4)
    except ValueError:pass
    else:raise AssertionError('Wrong stock accepted')
    for k in (0,.2):
        part=flat_parts.extract([obj],3,k)[0]
        assert len(part[1].marks)==len(data['paths'])-2
        assert abs(part[2]-220-k)<1e-6
        if len(part[1].marks)<188:
            # Preserve the actual projected lines and insert the additional
            # parallel scores in local mm before rotation and packing.
            marks=part[1].marks
            marks[3:3]=[[(x+i,y) for x,y in marks[0]] for i in range(3,187)]
        for turn in (True,False):
            w,h=(100,250) if turn else (250,100)
            placed=L.pack([part],w,h,3)
            file=path.with_suffix('.dxf')
            L.write(file,placed,w,h)
            doc=ezdxf.readfile(file)
            assert doc.units==4 and not doc.audit().errors
            ents=list(doc.modelspace())
            assert [e.dxf.layer for e in ents]==['ENGRAVE']*188+['CUT']*2
            assert all(not e.closed for e in ents[:187]) and all(e.closed for e in ents[187:])
            a,b=ents[0].get_points('xy')
            wanted=(53+k/2,23+k/2) if turn else (23+k/2,33+k/2)
            assert math.dist(a,wanted)<1e-5 and abs(math.dist(a,b)-20)<1e-5,(a,b,wanted)
            assert math.dist(b,(a[0]-20,a[1]) if turn else (a[0],a[1]+20))<1e-5
            file=path.with_suffix('.svg')
            L.write(file,placed,w,h)
            groups=ET.parse(file).getroot()
            assert [(g.get('id'),len(g)) for g in groups]==[('ENGRAVE',188),('CUT',2)]
    print('PASS END')

if __name__=='__main__':run()
