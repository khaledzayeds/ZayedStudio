"""Run with FreeCAD's python.exe (fc) or an isolated OCP python (ocp)."""
if __name__=='__main__':
    # FreeCAD initialization may overwrite names in the __main__ module.
    import bench
    raise SystemExit(0)
import time,sys,os,json,math,statistics,ctypes,traceback
from pathlib import Path
start=time.perf_counter()
here=Path(__file__).resolve().parent
os.chdir(here)
fc=sys.argv[1]=='fc'
name='fc' if fc else 'ocp'
results={'mode':name,'python':sys.version,'tests':[]}
def record(tag, data):
    results[tag]=data
    Path(name+'.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    print(tag,data,flush=True)
def rss():
    values=(ctypes.c_size_t*12)()
    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(values),ctypes.sizeof(values)):
        return round(values[2]/1048576,1)
def check(info,L,stage):
    v,dims,holes,valid,solids=info
    expected=(L*60-18*math.pi)*3
    holes=sorted(holes)
    assert valid and solids==1 and len(holes)==2,info
    err=max(abs(a-b) for a,b in zip(list(dims)+[n for p in holes for n in p],[L,60,3,20,30,3,L-20,30,3]))
    assert err<=.01 and abs(v-expected)<.001,info
    results['tests'].append(dict(stage=stage,length=L,volume=v,error_mm=err,volume_error=abs(v-expected),holes=holes))
if fc:
    import FreeCAD as App,Part,Sketcher
    record('import_seconds',time.perf_counter()-start)
    record('version',[App.Version()[:3],Part.OCC_VERSION])
    def info(s):
        b=s.BoundBox
        return s.Volume,[b.XLength,b.YLength,b.ZLength],[(f.Surface.Center.x,f.Surface.Center.y,f.Surface.Radius) for f in s.Faces if isinstance(f.Surface,Part.Cylinder)],s.isValid(),len(s.Solids)
    def create(rev=False):
        global doc
        doc=App.newDocument('ZayedTrial')
        sk=doc.addObject('Sketcher::SketchObject','Outline')
        pts=[App.Vector(x,y,0) for x,y in [(0,0),(260,0),(260,60),(0,60)]]
        C=Sketcher.Constraint
        for i in range(4):
            sk.addGeometry(Part.LineSegment(pts[i],pts[(i+1)%4]),False)
        for i in range(4):
            sk.addConstraint(C('Coincident',i,2,(i+1)%4,1))
            sk.addConstraint(C('Vertical' if i%2 else 'Horizontal',i))
        sk.addConstraint(C('Coincident',0,1,-1,1))
        sk.addConstraint(C('Distance',1,60.0))
        sk.renameConstraint(sk.addConstraint(C('Distance',0,260.0)),'PanelLength')
        obj=doc.addObject('Part::Extrusion','Board')
        obj.Base=sk
        obj.DirMode='Custom'
        obj.Dir=App.Vector(0,0,3)
        obj.LengthFwd=3.0
        obj.Solid=True
        for i in ([1,0] if rev else [0,1]):
            cyl=doc.addObject('Part::Cylinder','Hole'+str(i+1))
            cyl.Radius=3
            cyl.Height=5
            cyl.Placement=App.Placement(App.Vector(20,30,-1),App.Rotation())
            if i:cyl.setExpression('Placement.Base.x','Outline.Constraints.PanelLength - 20 mm')
            cut=doc.addObject('Part::Cut','ZayedPanel' if i==int(not rev) else 'FirstCut')
            cut.Base=obj
            cut.Tool=cyl
            obj=cut
        obj.Label='Zayed Panel'
        obj.addProperty('App::PropertyString','StockID','Zayed')
        obj.StockID='TEST-03'
        doc.recompute()
        assert sk.FullyConstrained
        for item in doc.Objects:
            try:item.Visibility=item==obj
            except Exception:pass
    def build(L):
        doc.Outline.setDatum(10,float(L))
        doc.recompute()
        return doc.ZayedPanel.Shape
    def exchange(s):
        s.exportStep(str(here/'fc.step'))
        return Part.read(str(here/'fc.step'))
    def copy_at(s,i):
        return s.translated(App.Vector(0,70*i,0))
    compound=Part.makeCompound
else:
    import OCP
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRep import BRep_Builder
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE,TopAbs_SOLID
    from OCP.TopoDS import TopoDS,TopoDS_Compound
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir,gp_Trsf,gp_Vec
    from OCP.TopLoc import TopLoc_Location
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.STEPControl import STEPControl_Reader,STEPControl_Writer,STEPControl_AsIs
    from OCP.IFSelect import IFSelect_RetDone
    record('import_seconds',time.perf_counter()-start)
    record('version',OCP.__version__)
    def parts(s,k):
        it=TopExp_Explorer(s,k)
        while it.More():
            yield it.Current()
            it.Next()
    def info(s):
        prop=GProp_GProps()
        BRepGProp.VolumeProperties_s(s,prop)
        b=Bnd_Box()
        BRepBndLib.AddOptimal_s(s,b,False,False)
        coords=[v for p in [b.CornerMin(),b.CornerMax()] for v in (p.X(),p.Y(),p.Z())]
        holes=[]
        for f in parts(s,TopAbs_FACE):
            face=BRepAdaptor_Surface(TopoDS.Face_s(f) if hasattr(TopoDS,'Face_s') else TopoDS.Face(f))
            if face.GetType()==GeomAbs_Cylinder:
                cyl=face.Cylinder()
                p=cyl.Location()
                holes.append((p.X(),p.Y(),cyl.Radius()))
        return prop.Mass(),[coords[i+3]-coords[i] for i in range(3)],holes,BRepCheck_Analyzer(s).IsValid(),len(list(parts(s,TopAbs_SOLID)))
    def create(rev=False):
        global reverse
        reverse=rev
    def build(L):
        s=BRepPrimAPI_MakeBox(L,60.,3.).Shape()
        for x in ([L-20.,20.] if reverse else [20.,L-20.]):
            tool=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,30,-1),gp_Dir(0,0,1)),3.,5.).Shape()
            cut=BRepAlgoAPI_Cut(s,tool)
            assert cut.IsDone()
            s=cut.Shape()
        return s
    def readfile(path):
        reader=STEPControl_Reader()
        assert reader.ReadFile(path)==IFSelect_RetDone
        assert reader.TransferRoots()>0
        return reader.OneShape()
    def exchange(s):
        writer=STEPControl_Writer()
        assert writer.Transfer(s,STEPControl_AsIs)==IFSelect_RetDone
        assert writer.Write('ocp.step')==IFSelect_RetDone
        return readfile('ocp.step')
    def copy_at(s,i):
        tr=gp_Trsf()
        tr.SetTranslation(gp_Vec(0,70*i,0))
        return s.Moved(TopLoc_Location(tr))
    def compound(shapes):
        c=TopoDS_Compound()
        builder=BRep_Builder()
        builder.MakeCompound(c)
        for s in shapes:builder.Add(c,s)
        return c
record('initial_mb',rss())
create()
for L in [260,320,260]:
    s=build(L)
    check(info(s),L,'resize')
check(info(exchange(s)),260,'STEP')
record('geometry','pass')
if fc:
    doc.UndoMode=1
    doc.openTransaction('Length')
    build(320)
    doc.commitTransaction()
    doc.undo()
    doc.recompute()
    check(info(doc.ZayedPanel.Shape),260,'undo')
    doc.redo()
    doc.recompute()
    check(info(doc.ZayedPanel.Shape),320,'redo')
    build(260)
    file=str(here/'Panel.FCStd')
    doc.saveAs(file)
    App.closeDocument(doc.Name)
    doc=App.openDocument(file)
    doc.recompute()
    check(info(doc.ZayedPanel.Shape),260,'open')
    assert doc.ZayedPanel.StockID=='TEST-03'
    check(info(build(320)),320,'rebuild after open')
    App.closeDocument(doc.Name)
    record('native','constrained, undo redo, saved, reopened, resized')
else:
    Path('panel.json').write_text(json.dumps({'length':260,'width':60,'thickness':3,'diameter':6,'edge':20}))
    check(info(build(json.loads(Path('panel.json').read_text())['length'])),260,'regenerate')
create(True)
check(info(build(260)),260,'reversed')
check(info(build(320)),320,'reversed')
check(info(build(260)),260,'reversed')
record('reverse','pass')
if fc:
    a=doc.ZayedPanel.Shape
    print('copy methods', [k for k in dir(a) if 'locat' in k.lower() or 'translat' in k.lower() or 'move' in k.lower()],flush=True)
    print('shared',a.isPartner(copy_at(a,1)),flush=True)
for count in (1,20,100):
    samples=[]
    for loop in range(20):
        L=320 if loop%2==0 else 260
        tic=time.perf_counter()
        base=build(L)
        out=base if count==1 else compound([copy_at(base,n) for n in range(count)])
        samples.append(round(1000*(time.perf_counter()-tic),3))
        if loop in (0,19):
            check(info(base),L,'perf'+str(count))
            assert (len(out.Solids) if fc else len(list(parts(out,TopAbs_SOLID))))==count
            if count>1:
                solids=out.Solids if fc else list(parts(out,TopAbs_SOLID))
                assert (solids[0].isPartner(solids[-1]) if fc else solids[0].IsPartner(solids[-1]))
                if fc:
                    assert abs(out.BoundBox.YLength-((count-1)*70+60))<.01
                else:
                    bbox=Bnd_Box()
                    BRepBndLib.AddOptimal_s(out,bbox,False,False)
                    assert abs(bbox.CornerMax().Y()-((count-1)*70+60))<.01
    record(str(count),dict(p50=statistics.median(samples),p95=sorted(samples)[18],rss_mb=rss(),ms=samples))
other='ocp.step' if fc else 'fc.step'
if Path(other).exists():
    check(info(Part.read(str(here/other)) if fc else readfile(other)),260,'cross STEP')
    record('cross',other)
record('pass',True)
if fc: App.closeDocument(doc.Name)
