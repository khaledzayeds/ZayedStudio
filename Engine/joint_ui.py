"""In-place transparent preview with optional separation and instance controls."""
from PySide6 import QtWidgets as W,QtCore as C
import FreeCAD as A,Part
from feature_panel import Panel,actor,strokes
import smart_joint as J

class Editor(Panel):
    def __init__(self,w,objects,edit):
        super().__init__(w)
        self.edit=edit
        self.objects=objects
        self.hint=w.t('Choose edge then face  ·  Click numbers to skip or restore tabs  ·  Click dimensions to edit/اختار الحافة ثم الوجه  •  اضغط رقم اللسان لاستبعاده أو إرجاعه  •  اضغط المقاس للتعديل')
        self.skipped=set(getattr(edit,'Skipped',[]))
        self.cached=None
        self.active=0
        self.marks=[]
        self.inputs={}
        self.pickers=[]
        layout=W.QVBoxLayout(self)
        heading=W.QLabel(w.t('Smart Joinery/تعشيق ذكي'))
        heading.setStyleSheet('font-size:15px;font-weight:600;color:#6ce2d4')
        layout.addWidget(heading)
        area=W.QScrollArea()
        area.setWidgetResizable(True)
        panel=W.QWidget()
        area.setWidget(panel)
        layout.addWidget(area,1)
        side=W.QVBoxLayout(panel)
        for i,label in enumerate(('1  Tab edge/١  حافة اللسان','2  Slot face/٢  وجه الفتحة')):
            btn=w.button(side,label,lambda j=i:self.activate(j))
            btn.setCheckable(True)
            combo=W.QComboBox()
            combo.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.addItem(w.t('Pick on model/اختار من المجسم'),None)
            for src in objects:
                for j,item in enumerate(src.Shape.Faces if i else src.Shape.Edges,1):
                    if i and not J.planar(item):continue
                    if not i and not (J.straight(item) or isinstance(item.Curve,Part.Circle)):continue
                    key=('Face' if i else 'Edge')+str(j)
                    combo.addItem(src.Label+' · '+key,(src.Name,key))
                    if edit and (src,key)==J.refs(edit)[i]:combo.setCurrentIndex(combo.count()-1)
            self.pickers.append((btn,combo))
            side.addWidget(combo)
            combo.currentIndexChanged.connect(lambda _,j=i:self.select(j))
        if not edit:
            self.suggestions=W.QComboBox()
            self.suggestions.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
            side.addWidget(self.suggestions)
            self.suggestions.hide()
            self.suggestions.activated.connect(self.useContact)
            w.button(side,'Find contacts/اكتشاف التلامس',self.findContacts)
        self.activate(0)
        form=W.QFormLayout()
        form.setRowWrapPolicy(W.QFormLayout.WrapLongRows)
        side.addLayout(form)
        values=J.settings(edit) if edit else J.DEFAULTS
        self.mode=W.QComboBox()
        for i,label in enumerate(('Tab and slot/لسان وفتحة','Captive nut/صامولة محبوسة','Wedge keys/مفاتيح إسفينية','Finger joint/تعشيق أصابع','Dovetail/ذيل حمامة','Blind mortise/نقر غير نافذ')):
            if not edit or (i==2)==(edit.Fastener==2):self.mode.addItem(w.t(label),i)
        self.mode.setCurrentIndex(self.mode.findData(values['Fastener']))
        side.insertWidget(0,self.mode)
        self.fitMode=W.QComboBox()
        for label in ('Nominal/اسمي','Loose/واسع','Press/ضغط','Custom/مخصص'):
            self.fitMode.addItem(w.t(label),label.split('/')[0])
        self.fitMode.setCurrentIndex(next((i for i,v in enumerate(J.FITS.values()) if v==values['Clearance']),3))
        for k,label in [('Count','Tabs/عدد الألسنة'),('Width','Width/العرض'),('Depth','Depth/العمق'),
                        ('StartMargin','Start/البداية'),('EndMargin','End/النهاية'),
                        ('Clearance','Total gap/الخلوص الكلي'),('ToolDiameter','Relief Ø/قطر التفريغ'),
                        ('Bore','Bore Ø/قطر الثقب'),('NutWidth','Nut width/عرض الصامولة'),('NutDepth','Nut depth/سمك الصامولة')]:
            if k=='Count':
                box=W.QSpinBox()
                box.setLocale(C.QLocale.c())
                box.setRange(1,100)
                box.setValue(values[k])
            else:
                box=w.spin(values[k],-100 if k=='Clearance' else 0)
                box.setSuffix(' mm')
                box.setSingleStep(.05 if k=='Clearance' else 1.)
                if k=='Depth':box.setSpecialValueText(w.t('Through/نافذ'))
                if k=='ToolDiameter':box.setSpecialValueText(w.t('Off/بدون'))
                if k=='Clearance':form.addRow(w.t('Fit/التركيب'),self.fitMode)
            form.addRow(w.t(label),box)
            self.inputs[k]=box
            box.valueChanged.connect(self.queue)
        self.fitMode.currentIndexChanged.connect(self.setFit)
        self.form=form
        self.mode.currentIndexChanged.connect(self.setMode)
        self.setMode()
        self.setFit()
        for k,label in [('FollowFace','Follow face/تتبع الوجه'),('Reverse','Reverse spacing/عكس التوزيع'),('Suppressed','Suppress joint/إيقاف الوصلة')]:
            box=W.QCheckBox(w.t(label))
            box.setChecked(values[k])
            box.toggled.connect(self.queue)
            self.inputs[k]=box
            side.addWidget(box)
        self.info=W.QLabel()
        self.info.setMinimumHeight(46)
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.actions(layout,self.commit)
        self.explode=W.QCheckBox(w.t('Exploded preview/معاينة مفككة'))
        self.explode.toggled.connect(self.changeView)
        layout.insertWidget(2,self.explode)
        self.reset=w.button(layout,'Restore all tabs/استعادة كل الألسنة',self.restore)
        self.reset.setVisible(bool(self.skipped))

    def findContacts(self):
        self.suggestions.clear()
        self.options=[]
        for tab,slot in J.contacts(self.objects):
            self.options.append((tab,slot))
            self.suggestions.addItem(tab[0].Label+' · '+tab[1]+' → '+slot[0].Label+' · '+slot[1])
        self.suggestions.setVisible(bool(self.options))
        if self.options:self.useContact(0)
        else:self.info.setText(self.w.t('No full flat contacts · pick manually/لا يوجد تلامس مستوٍ كامل · اختر يدويًا'))

    def useContact(self,index):
        for (_,combo),(obj,key) in zip(self.pickers,self.options[index]):
            combo.setCurrentIndex(next(i for i in range(1,combo.count()) if combo.itemData(i)==(obj.Name,key)))
        self.activate(0)
        self.queue()

    def restore(self):
        self.skipped.clear()
        self.queue()

    def changeView(self):
        if self.cached is None:return
        self.clearPreview()
        self.preview()

    def toggle(self,index):
        if index not in self.skipped and len(self.skipped)+1>=self.inputs['Count'].value():
            self.info.setText(self.w.t('Keep at least one tab/احتفظ بلسان واحد على الأقل'))
            return
        self.skipped.symmetric_difference_update({index})
        self.queue()

    def sources(self):return self.objects

    def setMode(self):
        mode=self.mode.currentData()
        for k in ('Bore','NutWidth','NutDepth'):self.form.setRowVisible(self.inputs[k],mode==1)
        for k in ('Depth','ToolDiameter'):
            allowed=mode==0 or (k=='Depth' and mode in (4,5))
            if not allowed:self.inputs[k].setValue(0)
            self.form.setRowVisible(self.inputs[k],allowed)
        self.form.setRowVisible(self.inputs['Width'],mode!=3)
        if mode==1 and self.inputs['Count'].value()%2:self.inputs['Count'].setValue(2)
        self.queue()

    def setFit(self):
        field=self.inputs['Clearance']
        gap=J.FITS.get(self.fitMode.currentData())
        field.setEnabled(gap is None)
        if gap is not None:field.setValue(gap)

    def activate(self,i):
        self.active=i
        for j,(button,_) in enumerate(self.pickers):button.setChecked(i==j)

    def select(self,i):
        self.activate(1-i)
        self.queue()

    def pick(self,name,point):
        if not name:return
        i=self.active
        shape=self.w.d.getObject(name).Shape
        v=Part.Vertex(A.Vector(*point))
        dist,j=min((e.distToShape(v)[0],idx) for idx,e in enumerate(shape.Faces if i else shape.Edges,1))
        key=('Face' if i else 'Edge')+str(j)
        combo=self.pickers[i][1]
        index=next((k for k in range(1,combo.count()) if combo.itemData(k)==(name,key)),None)
        if index is None or dist>self.input.cam.GetParallelScale()*24/max(1,self.input.height()):
            self.info.setText(self.w.t('Pick closer to a valid reference/اختار أقرب للعنصر المطلوب'))
            return
        combo.setCurrentIndex(index)
        self.activate(1-i)

    def links(self):
        return [(self.w.d.getObject(data[0]),data[1]) if data else None
                for _,combo in self.pickers for data in [combo.currentData()]]

    def params(self):
        params={k:v.isChecked() if isinstance(v,W.QCheckBox) else v.value() for k,v in self.inputs.items()}
        params['Fastener']=self.mode.currentData()
        params['Skipped']=sorted(self.skipped)
        return params

    def queue(self,*_):
        if not self.ready:return
        self.cached=None
        self.timer.stop()
        self.apply.setEnabled(False)
        self.clearPreview()
        n=self.inputs['Count'].value()
        self.skipped.intersection_update(range(n))
        if len(self.skipped)==n:self.skipped.clear()
        self.reset.setVisible(bool(self.skipped))
        for item in self.marks:self.input.r.RemoveActor(item)
        self.marks.clear()
        for i,ref in enumerate(self.links()):
            if not ref:continue
            s=ref[0].Shape.getElement(ref[1])
            paths=[[tuple(p) for p in e.discretize(Deflection=.05)] for e in (s.Edges if i else [s])]
            if i:
                pts,tri=s.tessellate(.07)
                face=actor([tuple(p) for p in pts],tri,(.05,1,.79))
                face.GetProperty().SetOpacity(.25)
                face.PickableOff()
                self.input.r.AddActor(face)
                self.marks.append(face)
            line=strokes(paths,(1,.65,.05) if not i else (.1,1,.8))
            line.GetProperty().SetLineWidth(5)
            line.PickableOff()
            self.input.r.AddActor(line)
            self.marks.append(line)
        self.input.draw()
        self.info.setText(self.w.t('Select edge and face/اختار الحافة والوجه'))
        if all(self.links()):self.timer.start(180)

    def preview(self):
        try:
            links=self.links()
            if self.cached is None:
                anchors=[]
                self.cached=J.build(*links,self.params(),anchors),anchors
            (a,b,*keys),anchors=self.cached
            self.ghost([o.Name for o,key in links])
            normal=links[1][0].Shape.getElement(links[1][1]).normalAt(0,0)
            gap=(.09 if self.explode.isChecked() else 0)*max(s.BoundBox.DiagonalLength for s in (a,b))
            preview=[(a,gap,(.97,.67,.34)),(b,-gap,(.28,.8,.83))]
            if keys:preview.append((Part.makeCompound(keys),-gap*1.6,(.95,.43,.19)))
            for shape,offset,color in preview:
                s=shape.copy()
                s.translate(normal*offset)
                self.drawShape(s,color,.92 if gap or shape is not a and shape is not b else (.73 if shape is a else .43))
            for i,point in enumerate(anchors):
                self.callouts.append((point+normal*gap,str(i+1),i,0,-36))
            if anchors:
                if self.mode.currentData()!=3:self.dimension(anchors[0]+normal*gap,self.w.t('Width/عرض'),self.inputs['Width'],-66,78)
                if self.mode.currentData() in (0,4,5):
                    self.dimension(anchors[-1]+normal*gap,self.w.t('Depth/عمق'),self.inputs['Depth'],80,66)
            self.input.draw()
            shift=J.seating(*links,self.params()).Length
            count=len(anchors)-len(self.skipped) if anchors else 0
            self.info.setText(self.w.t('Active tabs/الألسنة النشطة')+f'  {count} / {len(anchors)}  ↕ {shift:.2f} mm'+
                              '\n+%.2f   −%.2f mm³'%(a.Volume-links[0][0].Shape.Volume,links[1][0].Shape.Volume-b.Volume))
            self.apply.setEnabled(True)
        except Exception as exc:self.info.setText(str(exc)[:170])

    def commit(self):
        try:obj=J.apply(*self.links(),self.params(),self.edit)
        except Exception as exc:
            self.info.setText(str(exc)[:170])
            return
        self.finish(obj)

def open_editor(w,objects,edit=None):
    if w.pencil.active or w.v.mode:raise ValueError(w.t('Finish sketching first/أنهي الرسم الأول'))
    sources=[a for a,_ in J.refs(edit)] if edit else [o for o in objects if len(o.Shape.Solids)==1]
    if len(sources)<2:raise ValueError(w.t('Place two touching parts first/ركّب قطعتين متلامستين الأول'))
    Editor(w,sources,edit).start()
