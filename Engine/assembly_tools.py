"""Assembly controls in the shared left property manager."""
from PySide6 import QtWidgets as W,QtCore as C
import FreeCAD as A
from feature_panel import PreviewPanel
import assembly_ops as ops,component_motion as CM
from pathlib import Path

V=A.Vector
VIEW={'Hide component':'Hide component/إخفاء المكوّن','Isolate':'Isolate/عزل',
      'Transparent':'Transparent/شفافية','Show all':'Show all/إظهار الكل'}
TOOLS={'Linear':'Linear components/تكرار مكونات خطي','Circular':'Circular components/تكرار مكونات دائري',
       'Mirror':'Mirror component/عكس مكوّن','Group':'Rigid subassembly/تجميع فرعي ثابت',
       'Path':'Insertion check/فحص مسار التركيب'}
def commands(w,add):
    import assembly_sequence
    add('Assembly status/حالة التجميع',lambda:Status(w))
    add('Assembly sequence/ترتيب التجميع',lambda:assembly_sequence.Sequence(w))
    for k,title in VIEW.items():add(title,lambda k=k:view(w,k))
    for k,title in TOOLS.items():add(title,lambda k=k:editor(w,k))
    add('Batch joints/تعشيق متعدد',lambda:batch(w))
    add('Cross lap/تعشيق متقاطع',lambda:cross(w))
    add('Edit source/تعديل الأصل',lambda:original(w))
    add('Reload component/تحديث المكوّن',lambda:replace(w,False))
    add('Replace component/استبدال المكوّن',lambda:replace(w,True))

def original(w):
    obj=ops.source(w.item())
    w.ribbon(0)
    w.showProperties(obj.Name)
    w.nodes[obj.Name].setExpanded(True)
    w.tree.scrollToItem(w.nodes[obj.Name])

def replace(w,choose):
    import context_parts as CP
    src=ops.source(w.item())
    if not getattr(src,'InsertedSolid',False):raise ValueError(w.t('Select an imported component/اختر مكوّنًا مستوردًا'))
    path=getattr(src,'OriginFile','')
    if choose or not path:
        path=W.QFileDialog.getOpenFileName(w,'STEP / FCStd','','STEP / FCStd (*.step *.stp *.FCStd *.fcstd)')[0]
    if not path:return
    parts=CP.read(path,w.d,w.visible_objects)
    if len(parts)!=1:raise ValueError(w.t('Choose a single-solid file/اختر ملفًا يحتوي جسمًا واحدًا'))
    if W.QMessageBox.question(w,src.Label,Path(path).name+'\n'+w.t('Update geometry and recheck mates?/تحديث الشكل وإعادة فحص العلاقات؟'))==W.QMessageBox.Yes:
        CP.replace(src,parts[0][1],path)
        w.changed(src)
        w.statusBar().showMessage(w.t('Review faces and interference before manufacture/راجع الأوجه والتداخلات قبل التصنيع'),10000)

def view(w,k):
    # Viewport only. Hidden parts remain in the document and in manufacturing checks.
    v=w.v
    if k!='Show all' and w.current not in v.items.values():raise ValueError(w.t('Select a visible part/اختر قطعة ظاهرة'))
    if not hasattr(v,'viewStyle'):v.viewStyle={}
    for actor,name in v.items.items():
        if k=='Show all':
            if actor in v.viewStyle:
                visible,opacity=v.viewStyle[actor]
                actor.SetVisibility(visible)
                actor.GetProperty().SetOpacity(opacity)
            continue
        if name!=w.current and k!='Isolate':continue
        v.viewStyle.setdefault(actor,(actor.GetVisibility(),actor.GetProperty().GetOpacity()))
        if k=='Transparent':
            op=actor.GetProperty()
            op.SetOpacity(.25 if op.GetOpacity()>.3 else v.viewStyle[actor][1])
        else:actor.SetVisibility(k=='Isolate' and name==w.current)
    if k=='Show all':v.viewStyle.clear()
    v.highlightFace()
    v.draw()
    w.statusBar().showMessage(w.t('Display only · checks and exports include hidden parts/العرض فقط · الفحص والتصدير يشملان القطع المخفية'),6000)

class Tool(PreviewPanel):
    def __init__(self,w,mode):
        super().__init__(w)
        self.mode=mode
        self.t=w.t
        self.objects={o.Name:o for o in w.visible_objects(w.d) if len(o.Shape.Solids)==1}
        if not self.objects:raise ValueError(w.t('Select one solid/اختر جسمًا واحدًا'))
        lay=self.setup(TOOLS[mode])
        self.hint=w.t('Select a component in the viewport/اختر مكوّنًا من المجسم')
        self.parts=W.QComboBox()
        self.parts.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        for key,obj in self.objects.items():self.parts.addItem(obj.Label,key)
        if w.current in self.objects:self.parts.setCurrentIndex(self.parts.findData(w.current))
        lay.addWidget(self.parts)
        self.parts.currentIndexChanged.connect(self.queue)
        if mode=='Group':
            self.name=W.QLineEdit(w.t('Group/مجموعة'))
            lay.addWidget(self.name)
            self.checks={}
            for key,obj in self.objects.items():
                b=W.QCheckBox(obj.Label)
                b.toggled.connect(self.queue)
                lay.addWidget(b)
                self.checks[key]=b
        else:
            self.axis=W.QComboBox()
            self.axis.addItems(['X','Y','Z','−X','−Y','−Z'] if mode=='Path' else ['X','Y','Z'])
            self.axis.setCurrentIndex(2 if mode in ('Path','Circular') else 0)
            self.axis.currentIndexChanged.connect(self.queue)
            lay.addWidget(self.axis)
            labels={'Linear':'Spacing · mm/الخطوة مم','Circular':'Angle per step · °/زاوية الخطوة °',
                    'Mirror':'Plane offset · mm/إزاحة المستوى مم','Path':'Travel · mm/المسافة مم'}
            lay.addWidget(W.QLabel(w.t(labels[mode])))
            self.step=w.spin({'Linear':120,'Circular':90,'Mirror':0,'Path':100}[mode])
            self.step.valueChanged.connect(self.queue)
            lay.addWidget(self.step)
            if mode=='Path':
                lay.addWidget(W.QLabel(w.t('Sample interval · mm/خطوة الفحص مم')))
                self.interval=w.spin(1,.01)
                lay.addWidget(self.interval)
                self.interval.valueChanged.connect(self.queue)
                self.apply.setText(w.t('Check/افحص'))
            elif mode!='Mirror':
                self.count=W.QSpinBox()
                self.count.setRange(2,128)
                self.count.valueChanged.connect(self.queue)
                lay.addWidget(W.QLabel(w.t('Total including source/العدد شامل الأصل')))
                lay.addWidget(self.count)
        lay.addWidget(self.info)
        lay.addStretch()
    def pick(self,name,point):
        if name not in self.objects:return
        if self.mode=='Group' and name!=self.parts.currentData():self.checks[name].toggle()
        else:self.parts.setCurrentIndex(self.parts.findData(name))
    def args(self):
        return (self.obj,self.mode,self.axis.currentIndex(),self.step.value(),2 if self.mode=='Mirror' else self.count.value())
    def render(self):
        self.input.showResult()
        self.obj=self.objects[self.parts.currentData()]
        if self.mode=='Group':
            self.followers=[]
            for key,b in self.checks.items():
                b.setEnabled(key!=self.obj.Name)
                if b.isEnabled() and b.isChecked():
                    CM.can_link(self.obj,self.objects[key])
                    self.followers.append(self.objects[key])
            if not self.followers:raise ValueError(self.t('Check followers below the leader/اختر القطع التابعة للقائد'))
            self.info.setText(self.obj.Label+' + '+str(len(self.followers)))
        elif self.mode=='Path':
            self.info.setText(self.t('Sampled withdrawal only · thin obstacles can be missed/فحص خروج متقطع قد يفوّت عوائق رفيعة'))
        else:
            _,kind,axis,step,n=self.args()
            shapes=[ops.duplicate(self.obj.Shape,kind,axis,step,i) for i in range(1,n)]
            import Part
            self.input.showResult(Part.makeCompound(shapes))
            self.info.setText(self.t('World axes · check interference after Apply/محاور عالمية · افحص التداخل بعد التطبيق'))
    def commit(self):
        if self.mode=='Path':
            i=self.axis.currentIndex()
            direction=V(*[(1 if i<3 else -1) if j==i%3 else 0 for j in range(3)])
            self.apply.setEnabled(False)
            try:
                objects=[o for o in self.w.visible_objects(self.w.d) if o.Shape.Solids]
                for n,(pos,hits) in enumerate(ops.path(self.obj,objects,direction,self.step.value(),self.interval.value())):
                    if n%10==0:
                        self.info.setText('%.2f mm'%pos)
                        W.QApplication.processEvents(C.QEventLoop.ExcludeUserInputEvents)
                self.info.setText((self.t('Blocked/عائق')+' · '+', '.join(hits)+' · %.2f mm'%pos) if hits else
                                  self.t('No overlap at sampled positions only/لا تداخل في نقاط الفحص فقط')+' · '+str(n+1))
            finally:self.apply.setEnabled(True)
            return
        if self.mode=='Group':self.created=ops.group(self.obj,self.followers,self.name.text())
        else:self.created=ops.pattern(*self.args())
        self.accept()

def editor(w,mode):
    dlg=Tool(w,mode)
    if dlg.exec():
        w.changed(dlg.created[-1])
        w.v.view('fit')

class Crossing(PreviewPanel):
    def __init__(self,w,edit):
        super().__init__(w)
        self.edit=edit
        self.objects=edit.LapParts if edit else [o for o in w.visible_objects(w.d) if len(o.Shape.Solids)==1]
        if len(self.objects)<2:raise ValueError(w.t('Two crossing boards required/اختر لوحين متقاطعين'))
        layout=self.setup('Cross lap/تعشيق متقاطع')
        self.hint=w.t('Pick two crossing panels and their shared height axis/اختر لوحين متقاطعين ومحور ارتفاعهما المشترك')
        self.active=0
        def combo(labels,index):
            box=W.QComboBox()
            box.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
            box.addItems(labels)
            box.setCurrentIndex(index)
            box.currentIndexChanged.connect(self.queue)
            layout.addWidget(box)
            return box
        self.parts=[combo([o.Label for o in self.objects],i) for i in range(2)]
        for b in self.parts:b.setEnabled(not edit)
        self.axis=combo(['X','Y','Z'],edit.SplitAxis if edit else 2)
        layout.addWidget(W.QLabel(w.t('Total clearance · mm/الخلوص الكلي مم')))
        self.gap=w.spin(edit.LapClearance if edit else 0,0)
        self.gap.valueChanged.connect(self.queue)
        layout.addWidget(self.gap)
        self.reverse=W.QCheckBox(w.t('Reverse notches/عكس الفتحات'))
        self.reverse.setChecked(bool(edit and edit.ReverseLap))
        self.reverse.toggled.connect(self.queue)
        layout.addWidget(self.reverse)
        layout.addWidget(self.info)
        layout.addStretch()
    def pick(self,name,point):
        if self.edit:return
        for i,o in enumerate(self.objects):
            if name==o.Name:
                self.parts[self.active].setCurrentIndex(i)
                self.active=1-self.active
                return
    def args(self):
        return ([self.objects[b.currentIndex()] for b in self.parts],self.axis.currentIndex(),self.gap.value(),self.reverse.isChecked())
    def render(self):
        import Part
        self.input.showResult()
        shapes=ops.lap_shapes(*self.args())
        targets=[o for o in self.edit.InList if getattr(o,'LapSource',None)==self.edit] if self.edit else self.args()[0]
        self.input.showResult(Part.makeCompound(shapes),[o.Name for o in targets])
        self.info.setText(self.w.t('Intersection removed · 2 solids/أزيل التداخل · قطعتان'))
    def commit(self):
        self.result=ops.lap(*self.args(),edit=self.edit)
        self.accept()

def cross(w,edit=None):
    dlg=Crossing(w,edit)
    if dlg.exec():w.changed(dlg.result)

class Batch(PreviewPanel):
    def __init__(self,w,pairs):
        super().__init__(w)
        self.t=w.t
        lay=self.setup('Batch joints/تعشيق متعدد')
        self.hint=self.t('Pick the common receiver and check its donors/اختر اللوح المستقبل ثم الألواح ذات الألسنة')
        self.pairs=pairs
        self.base=W.QComboBox()
        self.base.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        for _,(obj,key) in pairs:
            if self.base.findData(obj.Name)<0:self.base.addItem(obj.Label,obj.Name)
        self.base.setCurrentIndex(max(0,self.base.findData(w.current)))
        lay.addWidget(self.base)
        self.checks=[]
        for (obj,key),(plate,face) in pairs:
            box=W.QCheckBox(obj.Label+' · '+key+' → '+face)
            box.setChecked(True)
            box.toggled.connect(self.queue)
            lay.addWidget(box)
            self.checks.append(box)
        self.kind=W.QComboBox()
        self.kind.addItems([w.t('Tab and slot/لسان وفتحة'),w.t('Finger joint/أصابع')])
        self.kind.currentIndexChanged.connect(self.queue)
        lay.addWidget(self.kind)
        self.count=W.QSpinBox()
        self.count.setRange(1,100)
        self.count.setValue(3)
        self.width=w.spin(10,.01)
        self.gap=w.spin(0,0)
        for key,field in [('Tabs/الألسنة',self.count),('Width · mm/العرض مم',self.width),('Clearance · mm/الخلوص مم',self.gap)]:
            lay.addWidget(W.QLabel(w.t(key)))
            lay.addWidget(field)
            field.valueChanged.connect(self.queue)
        self.base.currentIndexChanged.connect(self.queue)
        lay.addWidget(self.info)
        lay.addStretch()
    def pick(self,name,point):
        i=self.base.findData(name)
        if i>=0:self.base.setCurrentIndex(i)
    def args(self):
        import smart_joint as J
        pairs=[]
        for pair,box in zip(self.pairs,self.checks):
            active=pair[1][0].Name==self.base.currentData()
            box.setVisible(active)
            if active and box.isChecked():pairs.append(pair)
        self.width.setEnabled(self.kind.currentIndex()==0)
        return pairs,dict(J.DEFAULTS,Count=self.count.value(),Width=self.width.value(),Clearance=self.gap.value(),
                          Fastener=3*self.kind.currentIndex(),FollowFace=False)
    def render(self):
        import smart_joint as J,Part
        pairs,params=self.args()
        shapes=J.batch(pairs,params)
        self.input.showResult(Part.makeCompound(shapes),[obj.Name for pair in pairs for obj,_ in pair])
        self.info.setText(self.t('Joints/الوصلات')+' · '+str(len(pairs)))
    def commit(self):
        import smart_joint as J
        self.result=J.batch(*self.args(),commit=True)
        self.accept()

def batch(w):
    import smart_joint as J
    pairs=list(J.contacts(w.visible_objects(w.d)))
    if not pairs:raise ValueError(w.t('No full planar contacts/لا يوجد تلامس مستوٍ كامل'))
    dlg=Batch(w,pairs)
    if dlg.exec():w.changed(dlg.result)

from feature_panel import Panel
import face_mate as FM
class Status(Panel):
    """Classify explicit motion allowed by the branch model, not a constraint rank."""
    def __init__(self,w):
        super().__init__(w)
        t=w.t
        self.hint=t('Relative to parent · double click to inspect/الحركة بالنسبة للأصل · دبل كليك لعرض الخصائص')
        layout=W.QVBoxLayout(self)
        summary=W.QLabel()
        summary.setWordWrap(True)
        layout.addWidget(summary)
        self.rows=W.QListWidget()
        self.rows.setWordWrap(True)
        layout.addWidget(self.rows)
        self.objects=[]
        errors=0
        shown={o.Name for o in w.visible_objects(w.d) if o.Shape.Solids}
        for obj in w.d.Objects:
            bad='Invalid' in obj.State
            if bad:
                state=t('Invalid/خطأ')+' · '+obj.getStatusString()
                errors+=1
            elif FM.ours(obj):
                drive=getattr(obj,'DriveType','')
                state=(drive or getattr(obj,'RelationKind','') or t('Mate/تركيب'))+' · '+obj.MateBase[0].Label
                if drive:state+=' · '+str(2 if drive=='Cylindrical' else 1)+t(' driven axes/ محاور حركة')
            elif CM.seated(obj):state=t('Linked seat/ارتكاز مرتبط')+' · '+' + '.join(x.Label for x,k in CM.seat_refs(obj))
            elif CM.fixed(obj):state=t('Fixed/ثابت')
            elif getattr(obj,'FollowBase',None):state=t('Rigid/ثابت مع')+' · '+obj.FollowBase.Label
            elif ops.ours(obj):state=t('Linked/مرتبط')+' · '+obj.ArraySource.Label
            elif obj.Name not in shown:continue
            elif hasattr(obj,'JointSource') or hasattr(obj,'LapSource'):state=t('Joint output/ناتج تعشيق')
            else:state=t('Independent placement/موضع مستقل')
            self.objects.append(obj)
            self.rows.addItem(obj.Label+'\n'+state)
            if bad:self.rows.item(self.rows.count()-1).setForeground(C.Qt.red)
        summary.setText(t('Parts/قطع')+f' {len(shown)} · '+t('Errors/أخطاء')+' '+str(errors))
        self.rows.currentRowChanged.connect(self.preview)
        self.rows.itemDoubleClicked.connect(lambda _:self.inspect(self.rows.currentRow()))
        w.button(layout,'Properties/الخصائص',lambda:self.inspect(self.rows.currentRow()))
        w.button(layout,'Close/إغلاق',self.reject)
        self.mount()
    def preview(self,*args):
        index=self.rows.currentRow()
        if index>=0:self.w.statusBar().showMessage(self.objects[index].Label+' · '+self.hint)
    def pick(self,name,point):
        for i,o in enumerate(self.objects):
            if o.Name==name:self.rows.setCurrentRow(i)
    def inspect(self,i):
        if i<0:return
        name=self.objects[i].Name
        self.reject()
        if name in self.w.nodes:self.w.showProperties(name)
    def reject(self):
        if self.ready:self.unmount()
