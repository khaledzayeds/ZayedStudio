"""Wood Bend face picking and temporary live preview."""
from PySide6 import QtCore as C, QtWidgets as W
import FreeCAD as A
import wood, wood_bend as B

def add(w):
    old=B.feature(w.d)
    if not old:return start(w)
    src=old.Source
    w.pick(old.Name)
    w.ribbon(4)
    v=w.v
    frame=B.frame(src)
    box=B.local(src,frame).BoundBox
    frame.Base=frame.multVec(A.Vector(0,0,box.ZMax))
    w.bendSource=src.Name
    w.bendSign=1
    v.cancel()
    v.showResult(src.Shape,[old.Name])
    v.bendBounds=v.bounds
    b=src.Shape.BoundBox
    v.bounds=(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)
    v.begin('BendLine',0,frame)
    v.guides(old,True)
    v.draw()
    w.statusBar().showMessage(w.t('Drag another centerline • Esc cancels/اسحب خط ثنية جديد • Esc للإلغاء'))

def start(w):
    old=B.feature(w.d)
    if old:
        target=w.item() if w.item() in B.features(w.d) else old
        return edit(w,old.Source,B.spec(target),target)
    if not w.face:raise ValueError(w.t('Pick a broad board face first/اختار الوش الكبير للوح الأول'))
    src=w.d.getObject(w.face[0])
    frame=B.frame(src)
    wood.flat(wood.base(src))
    f=src.Shape.getElement(w.face[1])
    n=frame.Rotation.multVec(B.Z)
    if abs(n.dot(f.normalAt(0,0)))<.99999:
        raise ValueError(w.t('Pick a broad board face/اختار الوش الكبير للوح'))
    local=frame.inverse().multVec(f.CenterOfMass)
    w.bendSource=src.Name
    w.bendSign=1 if n.dot(f.normalAt(0,0))>0 else -1
    frame.Base=frame.Base+n*local.z
    w.ribbon(4)
    w.v.begin('BendLine',0,frame)
    w.statusBar().showMessage(w.t('Drag a centerline at any angle • Esc cancels/اسحب خط المركز بالميل المطلوب • Esc للإلغاء'))

def drawn(w,a,b):
    src=w.d.getObject(w.bendSource)
    deg,center=B.line(a,b)
    vertical=deg==0
    box=B.local(src,B.frame(src)).BoundBox
    span=box.XLength if vertical else box.YLength
    r=min(25.,max(1.,span/10))
    w.v.highlightFace()
    edit(w,src,(vertical,center,w.bendSign*90,r,False,deg))

from feature_panel import PreviewPanel

class Editor(PreviewPanel):
    def __init__(self,w,src,args,target):
        super().__init__(w)
        self.w=w
        self.src=src
        self.target=target
        self.old=B.feature(w.d)
        lay=self.setup('Wood Bend/ثنية خشب')
        self.first=True
        def field(label,v,low,high,angle=False):
            lay.addWidget(W.QLabel(w.t(label)))
            s=w.spin(v,low,angle)
            s.setMaximum(high)
            lay.addWidget(s)
            return s
        self.axis=field('Tilt from vertical/ميل الخط عن الرأسي',B.normal(args),-180,180,True)
        self.center=field('Normal offset • mm/البُعد العمودي عن الأصل • مم',args[1],-1e6,1e6)
        self.angle=field('Angle/الزاوية',args[2],-175,175,True)
        self.radius=field('Inside radius • mm/نصف القطر الداخلي • مم',args[3],.01,1e6)
        self.swap=W.QCheckBox(w.t('Swap moving side/بدّل الطرف المتحرك'))
        self.swap.setChecked(args[4])
        lay.addWidget(self.swap)
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        note=W.QLabel(w.t('Geometric preview only • Test on stock/معاينة هندسية فقط • اختبر على عينة'))
        note.setStyleSheet('color:#f4bf7d')
        note.setWordWrap(True)
        lay.addWidget(note)
        lay.addStretch()
        for signal in [self.center.valueChanged,self.angle.valueChanged,self.radius.valueChanged,
                       self.swap.toggled,self.axis.valueChanged]:
            signal.connect(self.queue)
    def args(self):
        return self.axis.value()==0,self.center.value(),self.angle.value(),self.radius.value(),self.swap.isChecked(),self.axis.value()
    def render(self):
        v=self.w.v
        shape=B.preview(self.src,self.args(),self.target)
        v.showResult(shape,[self.old.Name if self.old else self.src.Name])
        b=shape.BoundBox
        v.bounds=(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)
        if self.first:
            v.view('iso')
            self.first=False
        self.dimension(b.Center,self.w.t('Angle/زاوية'),self.angle,85,68)
        self.dimension(b.Center,'R',self.radius,-90,-50)
        run=B.allowance(wood.base(self.src).Length.Value,self.angle.value(),self.radius.value())
        self.info.setText(self.w.t('Bend zone/منطقة الثنية')+'   %.2f mm'%run)
    def commit(self):
        self.resultObject=B.update(self.src,self.args(),self.target)
        self.accept()

def edit(w,src,args,target=None):
    bounds=w.v.bounds
    dialog=Editor(w,src,args,target)
    try:ok=dialog.exec()
    finally:w.v.bounds=bounds
    if ok:
        w.changed(dialog.resultObject)
        w.v.view('iso')
