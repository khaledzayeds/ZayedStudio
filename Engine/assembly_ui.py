from PySide6 import QtWidgets as W
import assembly as J

NAMES={'Finger':'Finger joint/أصابع','Tabs':'Tab and slot/ألسنة وفتحات','Butt':'Butt/تلامس مباشر',
       'Lap':'Half lap/نص على نص','Reverse':'Reverse lap/نص على نص عكسي'}
AXES=['Side • X/جانب أو فاصل • X','Front or back • Y/واجهة أو ظهر • Y','Shelf • Z/قاعدة أو رف • Z']

def start(w):
    if w.confirm():
        w.install(J.create())
        w.ribbon(6)

def require(w):
    p=J.root(w.d)
    if not p:raise ValueError(w.t('Start a new assembly/افتح تجميع جديد الأول'))
    return p

def finish(w,o):
    w.changed(o)
    w.ribbon(6)
    w.v.view('iso' if len(J.parts(w.d))<=1 else 'fit')

def properties(w,o):
    f=w.fields
    def label(s):
        q=W.QLabel(w.t(s))
        q.setWordWrap(True)
        f.addWidget(q)
    if o==J.root(w.d):
        for k,text,v in zip(J.FIELDS,['Width X/العرض X','Depth Y/العمق Y','Height Z/الارتفاع Z','Stock thickness/سُمك الألواح','Target finger pitch/خطوة الأصابع التقريبية','Kerf • DXF/عرض القطع • DXF'],J.values(o)):
            label(text)
            s=w.spin(v,0)
            w.inputs[k]=s
            f.addWidget(s)
        w.applySizes=w.button(f,'Apply dimensions/تطبيق الأبعاد',lambda:finish(w,J.update(w.d,vals=[w.inputs[k].value() for k in J.FIELDS])),'action')
        w.button(f,'Add panel/إضافة لوح',lambda:edit(w))
        label('Shared dimensions for all boards/الأبعاد مشتركة بين الألواح')
        return
    data=J.config(o.Assembly)
    axis,pos,_=data['boards'][o.Name]
    label(AXES[axis])
    label('%.2f %%'%pos)
    w.button(f,'Edit panel/تعديل اللوح',lambda:edit(w,o),'action')
    w.button(f,'Dimensions/أبعاد التجميع',lambda:w.pick(o.Assembly.Name))
    options={}
    for other in J.parts(w.d):
        k=J.key(o.Name,other.Name)
        if k not in data['joints']:continue
        label(w.t('Joint with /الوصلة مع ')+other.Label)
        combo=W.QComboBox()
        for mode in J.types(data['boards'][o.Name],data['boards'][other.Name]):
            combo.addItem(w.t(NAMES[mode]),mode)
        combo.setCurrentIndex(combo.findData(data['joints'][k]))
        f.addWidget(combo)
        options[k]=combo
    w.joints=options
    if options:
        def apply():
            J.update(w.d,joins={k:c.currentData() for k,c in options.items()})
            w.changed(o)
        w.applyJoints=w.button(f,'Apply joints/تطبيق الوصلات',apply,'action')
    def remove():
        if W.QMessageBox.question(w,'Zayed Studio',w.t('Remove this panel?/حذف اللوح ده؟'))==W.QMessageBox.Yes:
            finish(w,J.update(w.d,target=o,remove=True))
    w.button(f,'Remove panel/حذف اللوح',remove)

from feature_panel import PickPanel

class Editor(PickPanel):
    def __init__(self,w,o):
        super().__init__(w)
        lay=self.setup('Panel/لوح')
        self.target=o
        self.sources=J.parts(w.d)
        self.hint=w.t('Click a point on a cross panel or drag the arrow/اختار موضع على لوح متعامد أو اسحب السهم')
        p=J.root(w.d)
        seq=J.parts(w.d)
        data=J.config(p)
        axis,pos,name=data['boards'][o.Name] if o else (2 if not seq else 0,0,'Panel '+str(len(seq)+1))
        self.name=W.QLineEdit(name)
        self.axis=W.QComboBox()
        self.axis.addItems([w.t(x) for x in AXES])
        self.axis.setCurrentIndex(axis)
        self.position=w.spin(pos,0)
        self.position.setMaximum(100)
        self.position.setSuffix(' %')
        self.mm=w.spin(0,0)
        self.mm.setSuffix(' mm')
        for title,field in [('Name/اسم اللوح',self.name),('Plane/اتجاه اللوح',self.axis),('Position from start/الموقع من بداية المحور',self.position)]:
            lay.addWidget(W.QLabel(w.t(title)))
            lay.addWidget(field)
        lay.addWidget(W.QLabel(w.t('Offset from start/البعد عن بداية المحور')))
        lay.addWidget(self.mm)
        buttons=W.QHBoxLayout()
        lay.addLayout(buttons)
        for pct,title in [(0,'Start/البداية'),(50,'Middle/المنتصف'),(100,'End/النهاية')]:
            w.button(buttons,title,lambda pct=pct:self.position.setValue(pct))
        self.position.setDecimals(7)
        self.mm.valueChanged.connect(lambda val:self.position.setValue(100*val/self.mm.maximum()) if self.mm.maximum() else None)
        self.position.valueChanged.connect(self.preview)
        self.axis.currentIndexChanged.connect(self.preview)
        self.first=True

    def pick(self,name,point):
        p=J.root(self.w.d)
        data=J.config(p)
        if name not in data['boards']:return
        sourceAxis,pct,_=data['boards'][name]
        axis=self.axis.currentIndex()
        if sourceAxis==axis:
            self.position.setValue(pct)
        else:
            dims=J.values(p)
            self.position.setValue(100*(point[axis]-dims[3]/2)/(dims[axis]-dims[3]))

    def render(self):
        p=J.root(self.w.d)
        dims=J.values(p)
        i=self.axis.currentIndex()
        offset=(dims[i]-dims[3])*self.position.value()/100
        self.mm.blockSignals(True)
        self.mm.setMaximum(dims[i]-dims[3])
        self.mm.setValue(offset)
        self.mm.blockSignals(False)
        data=J.config(p)
        name=self.target.Name if self.target else 'PreviewBoard'
        data['boards'][name]=[i,self.position.value(),self.name.text()]
        J.sync_joints(data)
        pos,cuts=J.compute(data,dims)
        shape=J.panel_shape(data,dims,name,pos,cuts)
        if self.target:self.ghost([name])
        self.drawShape(shape,(.94,.62,.25),.8)
        self.dimension(shape.BoundBox.Center,'XYZ'[i],self.mm)
        self.handles(shape.BoundBox.Center,[self.mm if j==i else None for j in range(3)])
        if self.first:
            self.input.bounds=(0,dims[0],0,dims[1],0,dims[2])
            self.input.view('iso')
            self.first=False
        self.info.setText(' × '.join(f'{n:g}' for n in dims[:3])+' mm   ·   '+f'{"XYZ"[i]} = {offset:.2f} mm')

    def commit(self):
        self.obj=J.update(self.w.d,target=self.target,panel=(self.axis.currentIndex(),self.position.value(),self.name.text()))
        self.accept()

def edit(w,o=None):
    require(w)
    dlg=Editor(w,o)
    if dlg.exec():finish(w,dlg.obj)

def explode(w,on):
    p=require(w)
    data=J.config(p)
    dims=J.values(p)
    for actor,name in w.v.items.items():
        if name not in data['boards']:continue
        axis,pct,_=data['boards'][name]
        delta=[0.,0.,0.]
        if on:delta[axis]=(pct/100-.5)*dims[axis]*.9
        actor.SetPosition(*delta)
    if on:
        bounds=[actor.GetBounds() for actor,name in w.v.items.items() if name in data['boards']]
        if bounds:w.v.r.ResetCamera(tuple((min if i%2==0 else max)(b[i] for b in bounds) for i in range(6)))
        w.v.draw()
    else:w.v.view('fit')
