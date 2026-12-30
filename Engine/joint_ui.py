"""Pick in the original scene, inspect both solids in a linked exploded view."""
from PySide6 import QtWidgets as W,QtCore as C
import FreeCAD as A,Part
from edge_ui import SplitEditor,actor,strokes
import smart_joint as J

class Editor(SplitEditor):
    def __init__(self,w,objects,edit):
        super().__init__(w)
        self.edit=edit
        self.objects=objects
        self.hint=w.t('Left • select tab edge then receiving face    |    Right • exploded preview    |    Esc • cancel/الشمال اختار الحافة ثم الوجه المستقبل   •   اليمين معاينة مفككة')
        self.active=0
        self.marks=[]
        self.inputs={}
        self.pickers=[]
        layout=W.QVBoxLayout(self)
        layout.addWidget(W.QLabel(w.t('Smart Joinery/تعشيق ذكي')))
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
            combo.addItem(w.t('Pick in left view/اختار من اليسار'),None)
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
        self.activate(0)
        form=W.QFormLayout()
        form.setRowWrapPolicy(W.QFormLayout.WrapLongRows)
        side.addLayout(form)
        values=J.settings(edit) if edit else J.DEFAULTS
        self.mode=W.QComboBox()
        for i,label in enumerate(('Tab and slot/لسان وفتحة','Captive nut/صامولة محبوسة','Wedge keys/مفاتيح إسفينية')):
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
        for k,label in [('Reverse','Reverse spacing/عكس التوزيع'),('Suppressed','Suppress joint/إيقاف الوصلة')]:
            box=W.QCheckBox(w.t(label))
            box.setChecked(values[k])
            box.toggled.connect(self.queue)
            self.inputs[k]=box
            side.addWidget(box)
        self.info=W.QLabel()
        self.info.setMinimumHeight(46)
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.apply=w.button(layout,'Apply/تطبيق',self.commit,'action')
        self.apply.setEnabled(False)
        w.button(layout,'Cancel/إلغاء',self.reject)

    def sources(self):return self.objects

    def setMode(self):
        mode=self.mode.currentData()
        for k in ('Bore','NutWidth','NutDepth'):self.form.setRowVisible(self.inputs[k],mode==1)
        for k in ('Depth','ToolDiameter'):
            if mode:self.inputs[k].setValue(0)
            self.form.setRowVisible(self.inputs[k],mode==0)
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
        return params

    def queue(self,*_):
        if not self.ready:return
        self.timer.stop()
        self.apply.setEnabled(False)
        self.result.RemoveAllViewProps()
        for item in self.marks:self.input.r.RemoveActor(item)
        self.marks.clear()
        for i,ref in enumerate(self.links()):
            if not ref:continue
            s=ref[0].Shape.getElement(ref[1])
            paths=[[tuple(p) for p in e.discretize(Deflection=.05)] for e in (s.Edges if i else [s])]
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
            a,b,*keys=J.build(*links,self.params())
            normal=links[1][0].Shape.getElement(links[1][1]).normalAt(0,0)
            gap=.09*max(s.BoundBox.DiagonalLength for s in (a,b))
            preview=[(a,gap,(.97,.67,.34)),(b,-gap,(.28,.8,.83))]
            if keys:preview.append((Part.makeCompound(keys),-gap*1.6,(.95,.43,.19)))
            for shape,offset,color in preview:
                s=shape.copy()
                s.translate(normal*offset)
                pts,tris=s.tessellate(.07)
                self.result.AddActor(actor([tuple(p) for p in pts],tris,color))
                self.result.AddActor(strokes([[tuple(p) for p in e.discretize(Deflection=.07)] for e in s.Edges],(.04,.1,.14)))
            self.input.draw()
            self.info.setText(self.w.t('Exploded preview/معاينة مفككة')+'\n+%.2f   −%.2f mm³'%(a.Volume-links[0][0].Shape.Volume,links[1][0].Shape.Volume-b.Volume))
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
