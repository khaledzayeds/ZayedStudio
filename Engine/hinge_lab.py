"""Six test pieces from one selected bend. Exporting never changes the source part."""
from pathlib import Path
from PySide6 import QtCore as C,QtWidgets as W,QtGui as G
from Core import coupons as K
import living_hinge as H
import hinge_ui as HU
import wood_bend as B
import wood
import zayed_panels as panels

def write(samples,half,height,grip,kerf,path):
    slots,closed=K.layout(samples,half,height,grip,kerf)
    panels.write_paths(slots+closed,path,shared=True,open_count=len(slots))

class Piece(W.QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(165,108)
        self.sample=None
    def paintEvent(self,event):
        p=G.QPainter(self)
        p.setRenderHint(G.QPainter.Antialiasing)
        p.fillRect(self.rect(),G.QColor('#101b28'))
        if self.sample and not self.sample.error:
            slots,closed=self.data
            width,height=closed[-1][1][2]
            scale=min((self.width()-16)/width,(self.height()-16)/height)
            def poly(points):
                return G.QPolygonF([C.QPointF(self.width()/2+(x-width/2)*scale,
                                             self.height()/2-(y-height/2)*scale) for x,y in points])
            p.setPen(G.QPen(G.QColor('#ffdda5'),1.))
            p.setBrush(G.QColor('#d59b58'))
            p.drawPolygon(poly(closed[-1][1]))
            p.setPen(G.QPen(G.QColor('#182333'),max(1.2,scale*self.kerf)))
            p.setBrush(G.QColor('#101b28'))
            for _,path in closed[:-1]:p.drawPolygon(poly(path))
            for _,path in slots:p.drawPolyline(poly(path))
        elif self.sample:
            p.setPen(G.QColor('#ffca97'))
            p.drawText(self.rect().adjusted(12,6,-12,-6),C.Qt.AlignCenter|C.Qt.TextWordWrap,self.sample.error)
        p.end()

class Lab(W.QDialog):
    def __init__(self,w,o):
        super().__init__(w)
        self.w=w
        self.o=o
        self.zone=H.zone(o)
        self.half,_,_,self.kerf=self.zone
        self.setWindowTitle(w.t('Hinge lab/عينات الثني')+'   •   '+o.Label)
        size=w.screen().availableGeometry()
        self.resize(min(1150,size.width()-42),min(684,size.height()-55))
        self.setStyleSheet(w.styleSheet()+"""
            QFrame#card{background:#101b28;border:1px solid #385268;border-radius:7px}
            QCheckBox{color:#64dac7;font-weight:600}
            QLabel{color:#c6d8e9}
            """)
        self.applied=False
        layout=W.QVBoxLayout(self)
        head=W.QHBoxLayout()
        layout.addLayout(head)
        p=wood.base(o.Source)
        title=W.QLabel(w.t('HINGE LAB/عينات الثني')+'   •   '+o.Label)
        title.setStyleSheet('color:#65dfca;font-size:16px;font-weight:600')
        head.addWidget(title)
        head.addStretch()
        head.addWidget(W.QLabel('%s   ·   %.2f mm   |   Kerf %.2f mm   |   %.2f°   ·   R %.2f mm'%(p.BoardMaterial,p.Length.Value,self.kerf,o.BendAngle,o.InnerRadius.Value)))
        mid=W.QHBoxLayout()
        layout.addLayout(mid,1)
        scroll=W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(222)
        mid.addWidget(scroll)
        widget=W.QWidget()
        scroll.setWidget(widget)
        side=W.QVBoxLayout(widget)
        side.setSpacing(5)
        self.mode=W.QComboBox()
        self.mode.addItems([w.t('Compare patterns/مقارنة الأشكال'),w.t('Compare pitch/مقارنة المسافات')])
        side.addWidget(self.mode)
        self.pattern=W.QComboBox()
        for name in HU.labels[1:]:self.pattern.addItem(w.t(name))
        config=H.settings(o)
        self.pattern.setCurrentIndex(max(0,H.PATTERNS.index(config[0])-1))
        side.addWidget(self.pattern)
        self.fields=[]
        for label,value in zip(['Row pitch/المسافة بين الصفوف','Pitch step/فرق المسافة بين العينات',
                                'Slot length/طول الشق','Wood bridge/الخشب بين الشقوق','Edge margin/هامش الحافة',
                                'Sample height/ارتفاع العينة','Grip each side/طول كل طرف'],
                               [config[1],.25,*config[2:],70.,30.]):
            side.addWidget(W.QLabel(w.t(label)))
            s=w.spin(value,.01)
            s.setSingleStep(.25)
            s.setSuffix(' mm')
            side.addWidget(s)
            self.fields.append(s)
        self.fields[-2].setRange(40,500)
        self.fields[-1].setRange(16,300)
        side.addStretch()
        grid=W.QGridLayout()
        mid.addLayout(grid,1)
        self.cards=[]
        for i in range(6):
            frame=W.QFrame()
            frame.setObjectName('card')
            grid.addWidget(frame,i//3,i%3)
            box=W.QVBoxLayout(frame)
            row=W.QHBoxLayout()
            box.addLayout(row)
            tick=W.QCheckBox()
            tick.setChecked(True)
            row.addWidget(tick)
            tick.toggled.connect(self.summary)
            row.addStretch()
            pitch=W.QLabel()
            row.addWidget(pitch)
            pic=Piece()
            box.addWidget(pic,1)
            bottom=W.QHBoxLayout()
            box.addLayout(bottom)
            count=W.QLabel()
            bottom.addWidget(count)
            bottom.addStretch()
            use=w.button(bottom,'Use/استخدم',lambda i=i:self.use(i))
            self.cards.append((tick,pitch,pic,count,use))
        tip=W.QLabel(w.t('ID holes on left grip = sample number   •   Keep grain direction consistent when testing/عدد فتحات الطرف الأيسر هو رقم العينة   •   ثبّت اتجاه العروق بين العينات'))
        tip.setWordWrap(True)
        tip.setStyleSheet('color:#ffc282;padding:4px')
        layout.addWidget(tip)
        foot=W.QHBoxLayout()
        layout.addLayout(foot)
        self.info=W.QLabel()
        self.info.setWordWrap(True)
        foot.addWidget(self.info,1)
        self.export=w.button(foot,'Export samples DXF/تصدير عينات DXF',self.save,'action')
        w.button(foot,'Close/إغلاق',self.reject)
        for s in self.fields:s.valueChanged.connect(self.refresh)
        self.mode.currentIndexChanged.connect(self.refresh)
        self.pattern.currentIndexChanged.connect(self.refresh)
        for b in self.findChildren(W.QPushButton):b.setAutoDefault(False)
        self.refresh()
    def refresh(self,*_):
        vary=bool(self.mode.currentIndex())
        self.pattern.setEnabled(vary)
        self.fields[1].setEnabled(vary)
        pitch,step,length,gap,edge,self.heightMM,self.grip=[s.value() for s in self.fields]
        base=(H.PATTERNS[1+self.pattern.currentIndex()],pitch,length,gap,edge)
        configs=K.variants(base,step if vary else None)
        self.samples=K.compare(self.zone,configs,self.heightMM)
        for sample,(tick,label,pic,count,use) in zip(self.samples,self.cards):
            title=self.w.t(HU.labels[H.PATTERNS.index(sample.settings[0])])
            tick.setText('%02d   '%sample.number+title)
            tick.setEnabled(not sample.error)
            use.setEnabled(not sample.error)
            label.setText('%.4g mm'%sample.settings[1])
            count.setText(self.w.t('Paths/المسارات')+'   '+str(len(sample.paths)))
            pic.sample=sample
            pic.kerf=self.kerf
            if not sample.error:pic.data=K.layout([sample],self.half,self.heightMM,self.grip,self.kerf)
            pic.update()
        self.summary()
    def selected(self):
        return [s for s,card in zip(self.samples,self.cards) if not s.error and card[0].isChecked()]
    def summary(self,*_):
        samples=self.selected()
        self.export.setEnabled(bool(samples))
        if not samples:
            self.info.setText(self.w.t('Select valid samples/اختار عينات صالحة'))
            return
        size=K.extent(len(samples),self.half,self.heightMM,self.grip,self.kerf)
        self.info.setText(self.w.t('Selected/المحدد')+'   %d    •    '%len(samples)+self.w.t('Path bounds/أبعاد المسارات')+'   %.2f × %.2f mm'%size)
    def use(self,i):
        H.apply(self.o,self.samples[i].settings)
        self.applied=True
        self.accept()
    def filename(self):
        name=str(Path(self.w.d.FileName).parent/'Hinge-Samples.dxf') if self.w.d.FileName else 'Hinge-Samples.dxf'
        fn=W.QFileDialog.getSaveFileName(self,'Hinge samples',name,'DXF (*.dxf)')[0]
        if fn and not fn.lower().endswith('.dxf'):fn+='.dxf'
        return fn
    def save(self):
        path=self.filename()
        if path:
            write(self.selected(),self.half,self.heightMM,self.grip,self.kerf,path)
            self.info.setText(self.w.t('Saved/تم الحفظ')+'   '+Path(path).name)

def open_lab(w):
    o=w.item()
    if o not in B.features(w.d):raise ValueError(w.t('Select a bend in the tree/اختار ثنية من الشجرة'))
    if wood.base(o.Source).ToolKerf.Value>=K.HOLE:raise ValueError('Check kerf • راجع عرض القطع')
    dlg=Lab(w,o)
    try:
        dlg.exec()
        if dlg.applied:w.changed(o)
    finally:dlg.deleteLater()
