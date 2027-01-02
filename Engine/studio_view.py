from PySide6 import QtCore as C,QtWidgets as W,QtGui as G
import math, wood, wood_view
import vector_display
from dimensions import Notes
import vtkmodules.vtkRenderingOpenGL2, vtkmodules.vtkInteractionStyle
from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkPolyData,vtkCellArray
from vtkmodules.vtkFiltersCore import vtkPolyDataNormals
from vtkmodules.vtkRenderingCore import vtkActor,vtkPolyDataMapper,vtkRenderer,vtkCellPicker
Q=C.Qt
def actor(points,cells,color,lines=False):
    pts=vtkPoints()
    for p in points:pts.InsertNextPoint(*p)
    array=vtkCellArray()
    for c in cells:
        array.InsertNextCell(len(c))
        for i in c:array.InsertCellPoint(i)
    pd=vtkPolyData();pd.SetPoints(pts)
    mapper=vtkPolyDataMapper()
    if lines:
        pd.SetLines(array);mapper.SetInputData(pd)
    else:
        pd.SetPolys(array)
        normals=vtkPolyDataNormals();normals.SetInputData(pd)
        normals.SetFeatureAngle(42);normals.ConsistencyOn()
        mapper.SetInputConnection(normals.GetOutputPort())
    return mapped_actor(mapper,color,lines)

def mapped_actor(mapper,color,lines=False):
    ob=vtkActor();ob.SetMapper(mapper)
    mat=ob.GetProperty();mat.SetColor(*color)
    if lines:mat.LightingOff();mat.SetLineWidth(1.6)
    else:
        mat.SetInterpolationToPhong();mat.SetAmbient(.21);mat.SetDiffuse(.77);mat.SetSpecular(.32);mat.SetSpecularPower(36)
    return ob
def strokes(paths,color):
    pts=[];cells=[]
    for path in paths:
        n=len(pts);pts.extend(path)
        if len(pts)>n+1:cells.append(range(n,len(pts)))
    return actor(pts,cells,color,True)
class Canvas(QVTKRenderWindowInteractor):
    picked=C.Signal(str,object)
    drawn=C.Signal(str,object,object)
    cursorInfo=C.Signal(str)
    def __init__(self,parent):
        super().__init__(parent)
        self.setFocusPolicy(Q.StrongFocus)
        self.setMouseTracking(True)
        self.r=vtkRenderer()
        wood_view.light_studio(self.r)
        self.GetRenderWindow().AddRenderer(self.r)
        self.GetRenderWindow().SetMultiSamples(4)
        self.r.SetBackground(.065,.105,.16);self.r.SetBackground2(.145,.215,.295);self.r.GradientBackgroundOn()
        self.notes=Notes(self)
        self.cam=self.r.GetActiveCamera();self.cam.ParallelProjectionOn()
        self.panels={}
        self.navigation=None
        self.items={};self.scene=[];self.preview=None;self.start=None;self.mode='';self.anchor=None;self.z=0;self.gridOn=False
        self.frame=None;self.highlight=None;self.solidPreview=[];self.hidden=[]
        self.grid=strokes([[(i,-500,0),(i,500,0)] for i in range(-500,501,10)]+[[(-500,i,0),(500,i,0)] for i in range(-500,501,10)],(.5,.62,.73))
        self.grid.GetProperty().SetOpacity(.13);self.grid.GetProperty().SetLineWidth(1)
        self.axes=[strokes([[(-500,0,0),(500,0,0)]],(.78,.31,.32)),strokes([[(0,-500,0),(0,500,0)]],(.16,.65,.49))]
        self.bounds=(-80,160,-65,145,-20,40)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        # VTK rescales world geometry, but the dimension actors use display pixels.
        if hasattr(self,'cam'):self.notes.render()
    def draw(self):
        self.r.ResetCameraClippingRange()
        self.notes.render()
        self.GetRenderWindow().Render()
    def rebuild(self,objects,fit=True,progress=None):
        import zayed_forms as F
        previous=getattr(self,'formMeshes',{})
        self.formMeshes={}
        self.panels={}
        self.notes.set()
        self.cancel(redraw=False);self.highlight=None;self.solidPreview=[];self.hidden=[]
        self.viewStyle={}
        self.r.RemoveAllViewProps();self.items={};self.scene=[]
        bounds=[]
        for index,o in enumerate(objects):
            if progress:progress(index,len(objects))
            s=o.Shape
            if s.isNull():continue
            bb=s.BoundBox
            bounds.append((bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax))
            import zlib
            shade=zlib.crc32(o.Name.encode('utf8'))%5
            tint=((.22,.69,.78),(.36,.82,.72),(.17,.49,.69),(.44,.71,.91),(.27,.56,.56))[shade] if not hasattr(o,'PanelIndex') else [(.89,.60,.32),(.97,.76,.47),(.80,.47,.23)][o.PanelIndex//2]
            import part_refs
            support=part_refs.original(o)
            profile=getattr(o,'VectorProfile',None)
            if profile and profile.VectorFace:support=profile.VectorFace[0]
            visited=set()
            while getattr(support,'ArtFace',None) and support.Name not in visited:
                visited.add(support.Name)
                support=support.ArtFace[0]
            bent=support is not None and support.Name.startswith('WoodBend') and hasattr(support,'Source')
            board=wood.base(support.Source if bent else support)
            panel=hasattr(o,'PanelIndex') or (hasattr(o,'Assembly') and o.Name.startswith('Board'))
            if getattr(support,'LaserStock','')=='Birch':
                panel=True
                tint=(.96,.77,.52)
            if board:tint=wood.materials.get(board.BoardMaterial,tint)
            if hasattr(o,'Assembly') and o.Name.startswith('Board'):
                tint=[(.94,.64,.35),(.63,.36,.21),(.99,.81,.51),(.81,.47,.26)][int(o.Name[5:] or 0)%4]
            cached=vector_display.cached(o) if profile else None
            # Rigid placements keep the same extruded contour. Use the resolved
            # world frame without exposing a new sketch support on the follower.
            if not profile and support is not o and getattr(support,'VectorProfile',None):
                import panel_review
                try:
                    spec=panel_review.panel(o)
                    if spec:cached=vector_display.mesh(*spec)
                except (ValueError,RuntimeError,AttributeError):
                    cached=None
            if profile and not profile.VectorFace and not o.VectorCut:
                import panel_review
                try:
                    spec=panel_review.panel(o)
                    if spec:
                        cached=cached or vector_display.mesh(*spec)
                        self.panels[o.Name]=(s,spec,cached)
                except (ValueError,RuntimeError,AttributeError):
                    cached=None
            # Only Studio forms replace their whole TopoShape on every edit.
            # Cache one frame of mesh data, never mutable selection actors.
            reuse=F.ours(o) and not (board or panel or profile)
            entry=previous.get(o.Name) if reuse else None
            if entry and entry[0].isEqual(s):
                _,points,t,mesh,lines=entry
                self.formMeshes[o.Name]=entry
                self.scene.append(dict(name=o.Label,points=points,triangles=t,rgb=tint))
                for a in (mapped_actor(mesh,tint),mapped_actor(lines,(.045,.15,.22),True)):
                    self.r.AddActor(a);self.items[a]=o.Name
                continue
            mesh=None
            if cached or s.Faces:
                if cached:points,t=cached
                else:
                    v,t=s.tessellate(.12)
                    points=[tuple(p) for p in v]
                self.scene.append(dict(name=o.Label,points=points,triangles=t,rgb=tint))
                a=actor(points,t,tint);self.r.AddActor(a);self.items[a]=o.Name
                if reuse:mesh=a.GetMapper()
                if hasattr(o,'VectorData'):
                    a.GetProperty().SetColor(.18,.94,.8)
                    a.GetMapper().SetResolveCoincidentTopologyToPolygonOffset()
                    a.GetMapper().SetRelativeCoincidentTopologyPolygonOffsetParameters(-2,-2)
                if board or panel:
                    offset=getattr(o,'PanelIndex',0)
                    if panel and o.Name.startswith('Board'):offset=int(o.Name[5:] or 0)
                    folded=bent and board is not None
                    if folded:
                        from wood_bend import history
                        folded=any(not flat for _,flat in history(support))
                    wood_view.shade(a,board,points,offset=offset,folded=folded)
            if o.Name.startswith('WoodBend') and hasattr(o,'Source'):
                self.guides(o)
            if profile or getattr(o,'MoveSource',None) or getattr(o,'MatePart',None) or getattr(o,'JointSource',None):
                import FreeCAD
                marked=part_refs.scores(o)
                if marked:
                    f,lines=marked
                    line=strokes([[tuple(f.multVec(FreeCAD.Vector(x,y,.005))) for x,y in path]
                                  for path in lines],(.03,.18,.78))
                    line.PickableOff()
                    line.GetProperty().SetLineWidth(2)
                    self.r.AddActor(line)
                    self.items[line]=o.Name
            paths=[]
            for e in (() if profile or cached else s.Edges):
                try:paths.append([tuple(p) for p in e.discretize(Deflection=.12)])
                except Exception:pass
            if paths:
                a=strokes(paths,(.18,.095,.045) if board or panel else (.045,.15,.22) if s.Faces else (1,.71,.19))
                if board or panel:a.GetProperty().SetLineWidth(1.05)
                if mesh is not None:self.formMeshes[o.Name]=(s,points,t,mesh,a.GetMapper())
                self.r.AddActor(a);self.items[a]=o.Name
        self.bounds=tuple((min if i%2==0 else max)(b[i] for b in bounds) for i in range(6)) if bounds else (-80,160,-65,145,-20,40)
        for a in [self.grid]+self.axes:
            a.PickableOff();a.SetVisibility(self.gridOn);self.r.AddActor(a)
        if progress:progress(len(objects),len(objects))
        if fit:self.view('iso' if bounds else 'top')
        else:self.draw()
    def guides(self,o,temporary=False):
        import wood_bend as B
        seq=B.features(o.Document)
        if not seq:return
        if not temporary and not all(k.Flat for k in seq):
            from flex_rig import posed_slots
            lines=posed_slots(seq)
            if lines:
                slots=strokes(lines,(.06,.08,.10))
                slots.GetProperty().SetLineWidth(1.7)
                slots.PickableOff()
                self.r.AddActor(slots)
                self.items[slots]=o.Name
            return
        f=B.frame(o.Source)
        s=B.local(o.Source,f)
        b=s.BoundBox
        import living_hinge as H
        for k in seq:
            if not temporary and H.settings(k)[0]!='Off':
                paths=[[tuple(f.multVec(B.V(x,y,b.ZMax+.08))) for x,y in line] for line in H.paths(k)]
                slots=strokes(paths,(.07,.09,.12))
                slots.GetProperty().SetLineWidth(1.7)
                slots.PickableOff()
                self.r.AddActor(slots)
                self.items[slots]=o.Name
                continue
            rad=math.radians(B.normal(B.spec(k)))
            n=B.V(math.cos(rad),math.sin(rad),0)
            center=n*k.Center.Value+B.V(0,0,b.Center.z)
            along=B.Z.cross(n)*(b.DiagonalLength+center.Length+1)
            line=B.Part.makeLine(center-along,center+along)
            paths=[[tuple(f.multVec(B.V(p.Point.x,p.Point.y,b.ZMax+.08))) for p in e.Vertexes]
                   for e in s.common(line).Edges]
            if paths:
                a=strokes(paths,(1,.74,.14))
                a.GetProperty().SetLineWidth(3)
                a.PickableOff()
                self.r.AddActor(a)
                if temporary:self.solidPreview.append(a)
                else:self.items[a]=o.Name
    def view(self,kind):
        if self.mode:self.cancel()
        eye={'iso':(1,-1.4,1),'top':(0,0,1),'front':(0,-1,0),'right':(1,0,0),
             'left':(-1,0,0),'back':(0,1,0),'bottom':(0,0,-1)}.get(kind)
        if eye:
            self.cam.SetFocalPoint(0,0,0);self.cam.SetPosition(*eye)
            self.cam.SetViewUp(*( (0,1,0) if kind in ('top','bottom') else (0,0,1) ))
        self.r.ResetCamera(self.bounds)
        self.cam.SetParallelScale(max(2,self.cam.GetParallelScale()*.94))
        self.draw()
    def gridToggle(self):
        self.gridOn=not self.gridOn
        for a in [self.grid]+self.axes:a.SetVisibility(self.gridOn)
        self.draw()
    def xy(self,pos):
        s=self.devicePixelRatioF()
        return pos.x()*s,self.GetRenderWindow().GetSize()[1]-1-pos.y()*s
    def world(self,pos):
        r=self.r;r.SetWorldPoint(*self.cam.GetFocalPoint(),1);r.WorldToDisplay()
        r.SetDisplayPoint(*self.xy(pos),r.GetDisplayPoint()[2]);r.DisplayToWorld()
        x,y,z,w=r.GetWorldPoint()
        return (x/w,y/w,z/w)
    def translate(self,a,b):
        delta=[x-y for x,y in zip(a,b)]
        c=self.cam
        c.SetFocalPoint(*[x+y for x,y in zip(c.GetFocalPoint(),delta)])
        c.SetPosition(*[x+y for x,y in zip(c.GetPosition(),delta)])
    def wheelEvent(self,e):
        p=e.position();before=self.world(p)
        self.cam.SetParallelScale(max(.05,min(1e6,self.cam.GetParallelScale()*1.17**(-e.angleDelta().y()/120))))
        self.translate(before,self.world(p));self.draw();e.accept()
    def point(self,p):
        xyz=self.world(p)
        if self.frame:
            import FreeCAD as A
            local=self.frame.inverse().multVec(A.Vector(*xyz))
            xyz=local.x,local.y
        if self.mode not in ('Rectangle','Circle'):return tuple(round(n,1) for n in xyz[:2])
        x,y=xyz[:2]
        snap=self.profileSnap() and not W.QApplication.keyboardModifiers() & Q.AltModifier
        def precise(n):
            return float(round(n)) if snap else round(n,3)
        if self.mode=='Circle' and self.anchor:
            a,b=self.anchor
            r=math.hypot(x-a,y-b)
            if r and snap and round(r*2)>0:
                ratio=round(r*2)/(2*r)
                return a+(x-a)*ratio,b+(y-b)*ratio
        return precise(x),precise(y)
    def highlightFace(self,face=None,panel=None):
        if self.highlight:self.r.RemoveActor(self.highlight)
        self.highlight=None
        if face is not None:
            cached=getattr(self,'lastHighlight',None)
            if cached and cached[0].isEqual(face):
                self.highlight=cached[1]
            else:
                n=face.normalAt(0,0)
                if panel:
                    _,(_,frame,h),(points,cells)=panel
                    import FreeCAD as A
                    top=n.dot(frame.Rotation.multVec(A.Vector(0,0,h)))>0
                    count=len(points)//2
                    tri=[c for c in cells if (min(c)>=count if top else max(c)<count)]
                    self.highlight=actor(points,tri,(1,.63,.15))
                    self.highlight.SetPosition(*tuple(n*.015))
                else:
                    pts,tri=face.tessellate(.1)
                    self.highlight=actor([tuple(p+n*.015) for p in pts],tri,(1,.63,.15))
                self.lastHighlight=face,self.highlight
            self.highlight.PickableOff();self.r.AddActor(self.highlight)
        self.draw()
    def showResult(self,shape=None,hide=()):
        for a in self.solidPreview:self.r.RemoveActor(a)
        for a in self.hidden:a.VisibilityOn()
        self.solidPreview=[];self.hidden=[]
        if shape is not None:
            for a,name in self.items.items():
                if name in hide:a.VisibilityOff();self.hidden.append(a)
            pts,t=shape.tessellate(.1)
            self.solidPreview=[actor([tuple(p) for p in pts],t,(.37,.81,.95)),
                strokes([[tuple(p) for p in edge.discretize(Deflection=.15)] for edge in shape.Edges],(.04,.12,.15))]
            for a in self.solidPreview:a.PickableOff();self.r.AddActor(a)
        self.draw()
    def begin(self,mode,z,frame=None):
        self.notes.set()
        self.cancel();self.frame=frame;self.z=z
        if frame:
            import FreeCAD as A
            n=frame.Rotation.multVec(A.Vector(0,0,1))
            up=frame.Rotation.multVec(A.Vector(0,1,0))
            self.cam.SetFocalPoint(*frame.Base);self.cam.SetPosition(*(frame.Base+n*100))
            self.cam.SetViewUp(*up);self.view('fit')
            for a in [self.grid]+self.axes:a.VisibilityOff()
        else:self.view('top')
        self.mode=mode;self.setCursor(Q.CrossCursor);self.setFocus();self.draw()
    def cancel(self,redraw=True):
        self.navigation=None
        if hasattr(self,'numeric'):self.numeric.reset()
        self.awaiting=False
        for a in getattr(self,'bodyHidden',[]):a.VisibilityOn()
        self.bodyHidden=[]
        if self.mode=='BendLine' and hasattr(self,'bendBounds'):
            self.bounds=self.bendBounds
            del self.bendBounds
            self.showResult()
            self.r.ResetCamera(self.bounds)
        if self.preview:self.r.RemoveActor(self.preview)
        for a in [self.grid]+self.axes:a.SetVisibility(self.gridOn)
        self.preview=None;self.anchor=None;self.mode='';self.start=None;self.unsetCursor()
        if redraw:self.draw()
    def mousePressEvent(self,e):
        self.setFocus();p=e.position()
        if e.button()==Q.MiddleButton or (e.button()==Q.RightButton and not self.mode):
            pan=bool(self.mode or e.button()==Q.RightButton or e.modifiers() & Q.ShiftModifier)
            self.navigation=e.button(),pan,p
            return
        if self.navigation:return
        if not self.mode and e.button()==Q.LeftButton and self.notes.orient(p):return
        if self.mode and e.button()==Q.RightButton:self.cancel();return
        if self.anchor and self.awaiting and e.button()==Q.LeftButton:
            a,b,mode=self.anchor,self.point(p),self.mode
            self.cancel()
            if a!=b:self.drawn.emit(mode,a,b)
            return
        self.start=self.last=p
        if self.mode and e.button()==Q.LeftButton:self.anchor=self.point(p)
    def mouseMoveEvent(self,e):
        p=e.position()
        if self.navigation:
            button,pan,last=self.navigation
            if pan:self.translate(self.world(last),self.world(p))
            else:
                self.cam.Azimuth((last.x()-p.x())*.42)
                self.cam.Elevation((p.y()-last.y())*.42)
                self.cam.OrthogonalizeViewUp()
            self.navigation=button,pan,p
            self.draw()
            return
        if self.mode:
            x,y=self.point(p)
            self.cursorInfo.emit('U %.3f    V %.3f mm'%(x,y))
        if self.start is None:return
        if self.anchor:
            u,v=self.anchor;z=self.z+.03
            if self.mode=='BendLine':
                import wood_bend as B
                deg,_=B.line((u,v),(x,y))
                pts=[(u,v,z),(u if deg==0 else x,v if deg==90 else y,z)]
            elif self.mode=='Rectangle':pts=[(u,v,z),(x,v,z),(x,y,z),(u,y,z),(u,v,z)]
            else:
                r=math.hypot(x-u,y-v)
                pts=[(u+r*math.cos(i*math.pi/48),v+r*math.sin(i*math.pi/48),z) for i in range(97)]
            if self.preview:self.r.RemoveActor(self.preview)
            if self.frame:
                import FreeCAD as A
                pts=[tuple(self.frame.multVec(A.Vector(i,j,.05))) for i,j,k in pts]
            self.preview=strokes([pts],(1,.79,.12));self.r.AddActor(self.preview)
            self.draw()
    def mouseReleaseEvent(self,e):
        if e.button()!=Q.LeftButton:
            if self.navigation and e.button()==self.navigation[0]:self.navigation=None
            return
        if self.start is None:return
        if self.anchor:
            a=self.anchor;b=self.point(e.position());mode=self.mode
            if mode in ('Rectangle','Circle') and (a==b or (e.position()-self.start).manhattanLength()<2):
                self.awaiting=True
                self.numeric.show(e.position())
                return
            self.cancel()
            if a!=b:self.drawn.emit(mode,a,b)
        elif e.button()==Q.LeftButton and (e.position()-self.start).manhattanLength()<4:
            pick=vtkCellPicker();pick.SetTolerance(.002);pick.Pick(*self.xy(e.position()),0,self.r)
            self.picked.emit(self.items.get(pick.GetActor(),''),pick.GetPickPosition())
        self.start=None
    def keyPressEvent(self,e):
        if e.key()==Q.Key_Escape:self.cancel()
        elif e.key()==Q.Key_F:self.view('fit')
        else:e.ignore()
    def keyReleaseEvent(self,e):e.ignore()
