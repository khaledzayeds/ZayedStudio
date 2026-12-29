import FreeCAD as A, Part
import model as M, foundation as F, sketch_ops as X, artwork as Art
from Core import vector_art
from pathlib import Path
import ezdxf,math,json
root=Path(__file__).parent
svg=root/'Check24.svg'
svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="60mm" height="30mm" viewBox="0 0 600 300"><g transform="translate(100,50)"><path id="CUT" d="M0 0h200v200H0Z"/><path id="ENGRAVE" d="M300 0v200" stroke="blue" fill="none"/></g></svg>')
doc=ezdxf.new('R2010',units=4)
doc.layers.add('CUT')
doc.layers.add('ENGRAVE')
ms=doc.modelspace()
ms.add_lwpolyline([(10,5),(30,5),(30,25),(10,25)],close=True,dxfattribs={'layer':'CUT'})
ms.add_line((40,5),(40,25),dxfattribs={'layer':'ENGRAVE'})
dxf=root/'Check24.dxf'
doc.saveas(dxf)
for file in [svg,dxf]:
    data=vector_art.read(file)
    print(file.name,data['width'],data['height'])
    assert abs(data['width']-30)<1e-4 and abs(data['height']-20)<1e-4
    assert [r['op'] for r in data['paths']]==['Cut','Engrave']
    d=A.newDocument()
    d.UndoMode=1
    s=M.sketch(d)
    F.append(s,'Rectangle',(0,0),(200,100));X.check(s)
    pad=M.solid(s,False,6)
    target,sub=M.topface(pad)
    data.update(normal=[0,0,1],x=5,y=8,angle=90)
    preview=Art.build(pad,sub,data)
    expected=120000-400*6-(20*.5+3*.25*.25)*.3
    print('volume',preview.Volume,expected)
    assert abs(preview.Volume-expected)<.001
    o=Art.apply(pad,sub,data)
    assert abs(o.Shape.Volume-expected)<.001
    output=root/'face24.dxf'
    Art.export_face(o,output)
    exported=ezdxf.readfile(output)
    assert exported.units==4
    rows={e.dxf.layer:e for e in exported.modelspace()}
    assert set(rows)=={'CUT_INNER','CUT_OUTER','ENGRAVE'}
    for layer,width,height in [('CUT_OUTER',200,100),('CUT_INNER',20,20),('ENGRAVE',20,0)]:
        coords=list(zip(*rows[layer].get_points('xy')))
        for axis,n in zip(coords,(width,height)):assert abs(max(axis)-min(axis)-n)<1e-5
    assert not rows['ENGRAVE'].closed and rows['CUT_INNER'].closed
    Art.apply(pad,sub,dict(data,width=60,height=40),o)
    assert o.Shape.Volume<expected-7000
    d.undo();d.recompute()
    assert abs(o.Shape.Volume-expected)<.001
    for bad in (dict(data,x=180),dict(data,depth=6),dict(data,paths=[dict(data['paths'][1],op='Cut')])):
        try:Art.build(pad,sub,bad)
        except ValueError:pass
        else:raise AssertionError('Invalid design accepted')
    path=root/'Art24.FCStd'
    d.saveAs(str(path));A.closeDocument(d.Name)
    file.unlink()
    d=A.openDocument(str(path))
    d.UndoMode=1
    M.resize(d.Sketch,8,240)
    assert abs(d.Artwork.Shape.Volume-expected-24000)<.001
    print('PASS units, positioning, cut and engraving, undo and reopen without source')
    F.remove([d.Artwork])
    assert d.Pad.Visibility and d.getObject('Artwork') is None
    d.undo();d.recompute()
    assert d.getObject('Artwork') and not d.Pad.Visibility
    A.closeDocument(d.Name)
side=Part.makeBox(120,8,60)
d=A.newDocument()
obj=d.addObject('Part::Feature','SidePanel')
obj.Shape=side
sub='Face'+str(next(i for i,f in enumerate(side.Faces,1) if f.normalAt(0,0).y<-.99))
result=Art.build(obj,sub,dict(data,normal=[0,-1,0],angle=0))
assert abs(result.Volume-(120*8*60-400*8-(20*.5+3*.25*.25)*.3))<.001
print('PASS side face')
print('PASS END')
