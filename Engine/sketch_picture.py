"""Embedded raster underlay in local sketch coordinates. No manufacturing geometry."""
import base64, math
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W
import FreeCAD as A, model as M
from vtkmodules.vtkIOImage import vtkImageImport
from vtkmodules.vtkFiltersSources import vtkPlaneSource
from vtkmodules.vtkRenderingCore import vtkTexture,vtkPolyDataMapper,vtkActor

TITLE='Picture/صورة مرجعية'
Q=C.Qt

def encode(im):
    buf=C.QBuffer()
    buf.open(C.QIODevice.WriteOnly)
    if not im.save(buf,'PNG'):raise ValueError('PNG encoding failed')
    return base64.b64encode(buf.data()).decode('ascii')

def read(path):
    src=G.QImageReader(path)
    src.setAutoTransform(True)
    size=src.size()
    if max(size.width(),size.height())>3072:
        src.setScaledSize(size.scaled(3072,3072,Q.KeepAspectRatio))
    im=src.read()
    if im.isNull():raise ValueError(src.errorString())
    return im

def decode(s):
    im=G.QImage.fromData(base64.b64decode(s.TracePNG),'PNG')
    if im.isNull():raise ValueError('Invalid sketch image • صورة غير صالحة')
    return im

def attach(s,data,width,x,y,angle,opacity,show):
    for kind,key,value in [('String','TracePNG',data),('Float','TraceWidth',width),
            ('Float','TraceX',x),('Float','TraceY',y),('Float','TraceAngle',angle),
            ('Float','TraceOpacity',opacity),('Bool','TraceVisible',show)]:
        if key not in s.PropertiesList:s.addProperty('App::Property'+kind,key,'Sketch picture')
        setattr(s,key,value)

def corners(s,im,frame=None):
    from part_refs import sketch_frame
    if frame is None:frame=sketch_frame(s)
    a=math.radians(s.TraceAngle)
    u=A.Vector(math.cos(a),math.sin(a),0)*s.TraceWidth
    v=A.Vector(-u.y,u.x,0)*(im.height()/im.width())
    p=A.Vector(s.TraceX,s.TraceY,0)-(u+v)*.5
    return [frame.multVec(t) for t in (p,p+u,p+v,p+u+v)]

def display(view,s=None,fit=False):
    for a in getattr(view,'pictureHidden',[]):
        if a in view.items:a.VisibilityOn()
    view.pictureHidden=[]
    old=getattr(view,'picture',None)
    if old is not None:view.r.RemoveActor(old)
    view.picture=None
    if not getattr(s,'TraceVisible',False) or not s.TracePNG:
        view.pictureCache=None
        return
    cached=getattr(view,'pictureCache',None)
    if not cached or cached[0]!=s.TracePNG:
        im=decode(s).convertToFormat(G.QImage.Format_RGBA8888).mirrored(False,True)
        src=vtkImageImport()
        src.CopyImportVoidPointer(bytes(im.constBits()),im.sizeInBytes())
        src.SetDataScalarTypeToUnsignedChar()
        src.SetNumberOfScalarComponents(4)
        src.SetWholeExtent(0,im.width()-1,0,im.height()-1,0,0)
        src.SetDataExtentToWholeExtent()
        texture=vtkTexture()
        texture.SetInputConnection(src.GetOutputPort())
        texture.InterpolateOn()
        texture.RepeatOff()
        view.pictureCache=s.TracePNG,im,texture
    _,im,texture=view.pictureCache
    from part_refs import sketch_frame
    frame=sketch_frame(s)
    pts=corners(s,im,frame)
    # Keep the overlay just above a supporting face without touching picking.
    offset=frame.Rotation.multVec(A.Vector(0,0,.001))
    quad=vtkPlaneSource()
    quad.SetOrigin(*tuple(pts[0]+offset))
    quad.SetPoint1(*tuple(pts[1]+offset))
    quad.SetPoint2(*tuple(pts[2]+offset))
    mapper=vtkPolyDataMapper()
    mapper.SetInputConnection(quad.GetOutputPort())
    actor=vtkActor()
    actor.SetMapper(mapper)
    actor.SetTexture(texture)
    actor.PickableOff()
    actor.GetProperty().LightingOff()
    actor.GetProperty().SetOpacity(s.TraceOpacity/100)
    view.picture=actor
    view.r.AddActor(actor)
    dependent={o.Name for o in s.InListRecursive}
    view.pictureHidden=[a for a,name in view.items.items() if name in dependent and a.GetVisibility()]
    for a in view.pictureHidden:a.VisibilityOff()
    if fit:
        center=(pts[0]+pts[3])*.5
        cam=view.cam
        cam.SetFocalPoint(*center)
        cam.SetPosition(*(center+offset*100000))
        a=math.radians(s.TraceAngle)
        h=s.TraceWidth*im.height()/im.width()
        sn,cs=abs(math.sin(a)),abs(math.cos(a))
        cam.SetParallelScale(.56*max(h*cs+s.TraceWidth*sn,
            (h*sn+s.TraceWidth*cs)*view.height()/max(view.width(),1)))

class Measure(W.QGraphicsView):
    def __init__(self,dlg,im):
        super().__init__()
        self.dlg=dlg
        scene=W.QGraphicsScene(self)
        self.setScene(scene)
        self.pix=scene.addPixmap(G.QPixmap.fromImage(im))
        scene.setSceneRect(self.pix.boundingRect())
        self.setMinimumSize(360,300)
        self.setRenderHint(G.QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(W.QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setDragMode(W.QGraphicsView.DragMode.ScrollHandDrag)
        self.points=[]
        self.marks=[]
    def fit(self):
        self.fitInView(self.sceneRect(),Q.KeepAspectRatio)
    def wheelEvent(self,e):
        k=1.2 if e.angleDelta().y()>0 else 1/1.2
        if .01<self.transform().m11()*k<64:self.scale(k,k)
        e.accept()
    def mousePressEvent(self,e):
        self.down=e.pos()
        super().mousePressEvent(e)
    def mouseReleaseEvent(self,e):
        super().mouseReleaseEvent(e)
        p=self.mapToScene(e.pos())
        if e.button()!=Q.LeftButton or (self.down-e.pos()).manhattanLength()>3 or not self.sceneRect().contains(p):return
        if len(self.points)==2:self.reset()
        if self.points and C.QLineF(self.points[0],p).length()<1:return
        self.points.append(p)
        pen=G.QPen(G.QColor('#ed4851'),3)
        pen.setCosmetic(True)
        dot=self.scene().addEllipse(-4,-4,8,8,pen,G.QBrush(Q.white))
        dot.setFlag(W.QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        dot.setPos(p)
        self.marks.append(dot)
        if len(self.points)==2:
            line=C.QLineF(*self.points)
            self.marks.append(self.scene().addLine(line,pen))
            self.dlg.distance.setValue(line.length()*self.dlg.widthMM.value()/self.sceneRect().width())
            self.dlg.distance.setEnabled(True)
            self.dlg.distance.setFocus()
            self.dlg.distance.selectAll()
        self.dlg.ok.setEnabled(len(self.points)!=1)
    def reset(self):
        for m in self.marks:self.scene().removeItem(m)
        self.marks.clear()
        self.points.clear()
        self.dlg.distance.setEnabled(False)
        self.dlg.ok.setEnabled(True)

class Editor(W.QDialog):
    def __init__(self,w,im,s):
        super().__init__(w)
        self.setWindowTitle(w.t('Sketch picture/صورة الاسكتش'))
        self.resize(860,530)
        root=W.QHBoxLayout(self)
        self.canvas=Measure(self,im)
        root.addWidget(self.canvas,1)
        side=W.QWidget()
        side.setFixedWidth(254)
        root.addWidget(side)
        col=W.QVBoxLayout(side)
        hint=W.QLabel(w.t('Click two points and enter their distance. Wheel to zoom, drag to pan./اختار نقطتين واكتب المسافة بينهم. كبّر بالبكرة وحرّك بالسحب.'))
        hint.setWordWrap(True)
        col.addWidget(hint)
        form=W.QFormLayout()
        col.addLayout(form)
        def field(label,key,default,lo=-1e6,hi=1e6):
            b=w.spin(getattr(s,key,default),lo)
            b.setMaximum(hi)
            b.setKeyboardTracking(False)
            form.addRow(w.t(label),b)
            return b
        self.distance=field('Distance mm/مسافة مم','',1,.0001)
        self.distance.setEnabled(False)
        self.widthMM=field('Width mm/عرض مم','TraceWidth',150,.001)
        self.x=field('Center X/مركز X','TraceX',0)
        self.y=field('Center Y/مركز Y','TraceY',0)
        self.angle=field('Angle °/زاوية °','TraceAngle',0,-360,360)
        self.opacity=field('Opacity %/عتامة %','TraceOpacity',48,1,100)
        self.showPic=W.QCheckBox(w.t('Visible in sketch/إظهار في الاسكتش'))
        self.showPic.setChecked(getattr(s,'TraceVisible',True))
        col.addWidget(self.showPic)
        col.addStretch()
        def button(label,fn):
            b=W.QPushButton(w.t(label))
            b.setAutoDefault(False)
            b.clicked.connect(fn)
            col.addWidget(b)
            return b
        button('Fit picture/احتواء الصورة',self.canvas.fit)
        button('Reset points/مسح النقطتين',self.canvas.reset)
        self.ok=button('Apply/تطبيق',self.accept)
        self.ok.setObjectName('action')
        button('Cancel/إلغاء',self.reject)
        if getattr(s,'TracePNG',None):
            button('Remove picture/حذف الصورة',lambda:self.done(2))
        self.distance.valueChanged.connect(self.calibrate)
        self.widthMM.valueChanged.connect(self.manual)
        C.QTimer.singleShot(0,self.canvas.fit)
    def calibrate(self,value):
        if len(self.canvas.points)!=2:return
        width=value*self.canvas.sceneRect().width()/C.QLineF(*self.canvas.points).length()
        with C.QSignalBlocker(self.widthMM):self.widthMM.setValue(width)
        self.ok.setEnabled(self.widthMM.minimum()<=width<=self.widthMM.maximum())
    def manual(self):
        self.canvas.reset()

def editor(w):
    s=w.editing()
    data=getattr(s,'TracePNG','')
    if data:im=decode(s)
    else:
        path=W.QFileDialog.getOpenFileName(w,w.t(TITLE),'','Images (*.png *.jpg *.jpeg *.bmp)')[0]
        if not path:return
        im=read(path)
    dlg=Editor(w,im,s)
    result=dlg.exec()
    if not result:return
    if not s:
        w.begin('Picture')
        w.v.cancel()
    with M.transaction(w.d,'Sketch picture'):
        if not s:s=w.createSketch()
        if result==2:
            s.TraceVisible=False
            s.TracePNG=''
        else:
            attach(s,data or encode(im),dlg.widthMM.value(),dlg.x.value(),dlg.y.value(),
                   dlg.angle.value(),dlg.opacity.value(),dlg.showPic.isChecked())
    w.changed(s)
    w.editSketch()
