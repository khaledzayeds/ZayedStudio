from PySide6 import QtWidgets as W,QtCore as C
import body_pattern as P,body_ops as BO,wood

LABELS={'Move':'Move • Rotate/تحريك وتدوير','Mirror':'Mirror/انعكاس',
        'Instance':'Linked copy/نسخة مرتبطة',
        'Linear':'Linear pattern/تكرار خطي','Circular':'Circular pattern/تكرار دائري'}
NAMES={'Delta':'Step XYZ • mm/الخطوة XYZ مم','RowStep':'Row step XYZ • mm/خطوة الصف XYZ مم',
       'Axis':'Axis/محور','Degrees':'Angle °/زاوية °','Pivot':'Pivot XYZ • mm/مركز الدوران XYZ مم',
       'UseCenter':'Use body center/استخدم مركز الجسم','Offset':'Plane position • mm/موضع المستوى مم',
       'Keep':'Include original/احتفظ بالأصل','Count':'Total incl. original/العدد شامل الأصل','Rows':'Rows/الصفوف'}

from feature_panel import PickPanel

class Editor(PickPanel):
    def __init__(self,w,mode,choices,src,edit):
        super().__init__(w)
        self.w,self.mode,self.edit=w,mode,edit
        lay=self.setup(LABELS[mode])
        self.sources=choices
        self.fitOnce=True
        self.hint=w.t('Select a body on the model • click a dimension to edit/اختار الجسم من المشهد • اضغط المقاس لتعديله')
        self.combo=W.QComboBox()
        for o in choices:self.combo.addItem(o.Label,o.Name)
        self.combo.setCurrentIndex(choices.index(src))
        self.combo.setEnabled(not edit)
        lay.addWidget(self.combo)
        self.fields={}
        b=src.Shape.BoundBox
        other=next((o for o in choices if o!=src),None)
        center=other.Shape.BoundBox.Center if other else P.V()
        cfg=P.params(edit) if edit else dict(Delta=P.V(b.XLength+10,0,0),RowStep=P.V(0,b.YLength+10,0),
            Axis=0 if mode=='Mirror' else 2,Offset=b.XMax+5,UseCenter=mode=='Move',Pivot=center,
            Keep=mode=='Mirror',Count=6 if mode=='Circular' else 3,Rows=1,Degrees=360 if mode=='Circular' else 0)
        for key in P.FIELDS[mode]:
            val=cfg[key]
            label=w.t('Translation XYZ • mm/إزاحة XYZ مم' if key=='Delta' and mode in ('Move','Instance') else NAMES[key])
            line=W.QHBoxLayout()
            if P.TYPES[key]=='Vector':
                lay.addWidget(W.QLabel(label))
                line.setDirection(W.QBoxLayout.LeftToRight)
                boxes=[]
                for axis,n in zip('XYZ',val):
                    box=w.spin(n)
                    box.setDecimals(3)
                    box.setMinimumWidth(0)
                    box.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Fixed)
                    box.setPrefix(axis+' ')
                    line.addWidget(box)
                    boxes.append(box)
                    box.valueChanged.connect(self.schedule)
                self.fields[key]=boxes
            else:
                if key=='Axis':
                    box=W.QComboBox()
                    box.addItems(['X • YZ','Y • XZ','Z • XY'] if mode=='Mirror' else list('XYZ'))
                    box.setCurrentIndex(val)
                    box.currentIndexChanged.connect(self.schedule)
                elif P.TYPES[key]=='Bool':
                    box=W.QCheckBox(label)
                    box.setChecked(val)
                    box.toggled.connect(self.schedule)
                elif P.TYPES[key]=='Integer':
                    box=W.QSpinBox()
                    box.setRange(2 if key=='Count' else 1,256)
                    box.setValue(val)
                    box.valueChanged.connect(self.schedule)
                else:
                    box=w.spin(val)
                    if key=='Degrees':box.setRange(-360,360)
                    box.valueChanged.connect(self.schedule)
                if P.TYPES[key]!='Bool':line.addWidget(W.QLabel(label))
                line.addWidget(box)
                self.fields[key]=box
            lay.addLayout(line)
        self.combo.currentIndexChanged.connect(self.schedule)

    def pick(self,name,point):
        index=self.combo.findData(name)
        if index>=0 and not self.edit:self.combo.setCurrentIndex(index)

    def args(self):
        c={}
        for k,b in self.fields.items():
            if isinstance(b,list):c[k]=P.V(*(x.value() for x in b))
            elif k=='Axis':c[k]=b.currentIndex()
            elif P.TYPES[k]=='Bool':c[k]=b.isChecked()
            else:c[k]=b.value()
        return self.w.d.getObject(self.combo.currentData()),self.mode,c

    def schedule(self,*_):
        self.queue()

    def render(self):
        v=self.w.v
        v.showResult()
        self.apply.setEnabled(False)
        try:
            src,mode,c=self.args()
            for box in self.fields.get('Pivot',[]):box.setEnabled(not c['UseCenter'])
            for box in self.fields.get('RowStep',[]):box.setEnabled(c['Rows']>1)
            shape=P.build(src,mode,c)
            self.ghost([src.Name])
            for actor,_ in self.original:actor.GetProperty().SetOpacity(.4 if mode=='Instance' else .15)
            v.showResult(shape)
            b=shape.BoundBox
            if 'Delta' in self.fields:self.handles(b.Center,self.fields['Delta'])
            for i,field in enumerate(self.fields.get('Delta',[])):
                self.dimension(b.Center,'XYZ'[i],field,105,86-i*36)
            for key in ('Offset','Degrees'):
                if key in self.fields:self.dimension(b.Center,key,self.fields[key],-100,70)
            bounds=(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)
            if self.fitOnce:
                v.r.ResetCamera(tuple((min if i%2==0 else max)(n,v.bounds[i]) for i,n in enumerate(bounds)))
                self.fitOnce=False
            v.draw()
            self.info.setText(self.w.t('Solids/مجسمات')+' × %d   •   %.2f × %.2f × %.2f mm'%(
                len(shape.Solids),b.XLength,b.YLength,b.ZLength))
            self.apply.setEnabled(True)
        except Exception:raise

    def commit(self):
        self.obj=P.apply(*self.args(),edit=self.edit)
        self.accept()

def open_editor(w,mode,edit=None):
    if any(wood.tagged(o) for o in w.d.Objects):
        raise ValueError(w.t('Use a regular part/افتح ملف قطعة عادي'))
    choices=[edit.Source] if edit else BO.available(w.d)
    if not choices:raise ValueError(w.t('Extrude a body first/اعمل بثق لجسم الأول'))
    src=next((o for o in [w.item(),w.activeBody()] if o in choices),choices[-1])
    cam=w.v.r.GetActiveCamera()
    old=cam.NewInstance()
    old.DeepCopy(cam)
    dlg=Editor(w,mode,choices,src,edit)
    try:
        accepted=dlg.exec()
    finally:
        dlg.timer.stop()
        w.v.showResult()
        cam.DeepCopy(old)
        w.v.draw()
    if accepted:
        w.changed(dlg.obj)
        w.v.view('fit')
