if __name__=='__main__':
    import sheet_test
    raise SystemExit(0)
from pathlib import Path
import math
import zayed_sheet as S
from Core.workshop import estimate
import zayed_panels as B
from measure import read_dxf
def test():
    App=S.App
    d=S.create()
    o=d.SheetBend
    original=S.values(o)
    def verify():
        l,w,t,c,r,a,k,g=S.values(o)
        ba=abs(a)*math.pi/180*(r+k*t)
        expected=l*w*t if o.Flat else (l-ba+abs(a)*math.pi/180*(r+t/2))*w*t
        assert abs(o.Shape.Volume-expected)<.001,(o.Shape.Volume,expected)
        assert S.material_area(d)[0]==w*l
        if not o.Flat:
            rs=sorted(f.Surface.Radius for f in o.Shape.Faces if isinstance(f.Surface,S.Part.Cylinder))
            assert len(rs)==2 and abs(rs[0]-r)<1e-6 and abs(rs[1]-r-t)<1e-6
        print('PASS',S.values(o),o.Flat,round(ba,5),flush=True)
    verify()
    S.export(o,'Sheet-Cut.dxf')
    p=read_dxf('Sheet-Cut.dxf',1)['CUT']
    assert p.bounds==(0.,0.,260.15,100.15) and len(p.exterior.coords)==5
    print('DXF',p.bounds)
    S.change(o,original,True)
    verify()
    d.saveAs(str(Path('Sheet-Flat.FCStd').resolve()))
    S.change(o,original,False)
    verify()
    d.saveAs(str(Path('Sheet-Bend.FCStd').resolve()))
    App.closeDocument(d.Name)
    d=App.openDocument(str(Path('Sheet-Bend.FCStd').resolve()))
    o=d.SheetBend
    verify()
    v=(350,120,3,165,12,-65,.5,.2)
    S.change(o,v,False)
    verify()
    S.export(o,'Tests/Sheet-350.dxf')
    assert read_dxf('Tests/Sheet-350.dxf',1)['CUT'].bounds==(0.,0.,350.2,120.2)
    try:S.change(o,(100,100,2,3,12,90,.4,.15),False)
    except ValueError:pass
    else:raise AssertionError('invalid bend accepted')
    verify()
    App.closeDocument(d.Name)
    b=App.openDocument(str(Path('Box-350-4.FCStd').resolve()))
    B.export(b,'Tests/regression.dxf')
    assert Path('Tests/regression.dxf').read_bytes()==Path('Box-350-4.dxf').read_bytes()
    print('Box regression pass',S.material_area(b))
    assert estimate(500000,100,1000,1000,30,60,20,10,5,20,2)[2:]==(100.,125.,250.)
    print('Cost pass')
    App.closeDocument(b.Name)
test()
