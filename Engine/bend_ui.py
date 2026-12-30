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

class Editor(W.QDialog):
    def __init__(self,w,src,args,target):
        super().__init__(w)
        self.w=w
        self.src=src
        self.target=target
        self.old=B.feature(w.d)
        self.setWindowTitle(w.t('Wood Bend/ثنية خشب'))
        self.setFixedWidth(230)
        from workspace_ui import tool_layout
        lay=tool_layout(self,'Wood')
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
        self.info=W.QLabel()
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        note=W.QLabel(w.t('Geometric preview only • Test on stock/معاينة هندسية فقط • اختبر على عينة'))
        note.setStyleSheet('color:#f4bf7d')
        note.setWordWrap(True)
        lay.addWidget(note)
        self.apply=w.button(lay,'Apply/تطبيق',self.commit,'action')
        w.button(lay,'Cancel/إلغاء',self.reject)
        self.timer=C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.preview)
        for signal in [self.center.valueChanged,self.angle.valueChanged,self.radius.valueChanged,
                       self.swap.toggled,self.axis.valueChanged]:
            signal.connect(self.queue)
        self.preview()
    def queue(self,*_):
        self.apply.setEnabled(False)
        self.timer.start(75)
    def args(self):
        return self.axis.value()==0,self.center.value(),self.angle.value(),self.radius.value(),self.swap.isChecked(),self.axis.value()
    def preview(self):
        v=self.w.v
        try:
            shape=B.preview(self.src,self.args(),self.target)
            v.showResult(shape,[self.old.Name if self.old else self.src.Name])
            b=shape.BoundBox
            v.bounds=(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)
            v.view('iso')
            run=B.allowance(wood.base(self.src).Length.Value,self.angle.value(),self.radius.value())
            self.info.setText(self.w.t('Bend zone/منطقة الثنية')+'   %.2f mm'%run)
            self.apply.setEnabled(True)
        except Exception as exc:
            v.showResult()
            self.info.setText(str(exc))
            self.apply.setEnabled(False)
    def commit(self):
        self.resultObject=B.update(self.src,self.args(),self.target)
        self.accept()

def edit(w,src,args,target=None):
    bounds=w.v.bounds
    dialog=Editor(w,src,args,target)
    dialog.move(w.inspector.mapToGlobal(C.QPoint(0,5)))
    try:ok=dialog.exec()
    finally:
        dialog.timer.stop()
        w.v.showResult()
        w.v.bounds=bounds
        dialog.deleteLater()
    if ok:w.changed(dialog.resultObject)
    w.v.view('iso')
