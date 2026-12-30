"""Flat strip editor. Preview is transient until Apply."""
from PySide6 import QtCore as C,QtWidgets as W,QtGui as G
import living_hinge as H
import wood_bend as B
import math

labels=('Off/بدون شقوق','Staggered/مستقيم متبادل','Wave/موجة','Morse/مورس',
        'Hex/سداسي','Zigzag/متعرج','Stair/سلّم')

class Strip(W.QWidget):
    def __init__(self,zone):
        super().__init__()
        self.zone=zone
        self.lines=[]
        self.setMinimumSize(470,230)
    def paintEvent(self,event):
        p=G.QPainter(self)
        p.setRenderHint(G.QPainter.Antialiasing)
        p.fillRect(self.rect(),G.QColor('#101c29'))
        h,l,r,kerf=self.zone
        lo=min(l[0],r[0])
        hi=max(l[1],r[1])
        scale=min((self.width()-36)/(hi-lo),(self.height()-36)/(2*h))
        def xy(x,y):return C.QPointF(self.width()/2+(y-(hi+lo)/2)*scale,self.height()/2+x*scale)
        p.setBrush(G.QColor('#cf985c'))
        p.setPen(G.QPen(G.QColor('#ffda9f'),1.2))
        p.drawPolygon(G.QPolygonF([xy(-h,l[0]),xy(-h,l[1]),xy(h,r[1]),xy(h,r[0])]))
        p.setPen(G.QPen(G.QColor('#162332'),max(1.35,kerf*scale)))
        for line in self.lines:p.drawPolyline(G.QPolygonF([xy(*pt) for pt in line]))
        p.end()

class Editor(W.QDialog):
    def __init__(self,w,o):
        super().__init__(w)
        self.o=o
        self.w=w
        self.setWindowTitle(w.t('Living Hinges/شقوق الثني')+'   •   '+o.Label)
        self.resize(835,470)
        from workspace_ui import tool_layout
        lay=tool_layout(self,'Living',W.QHBoxLayout)
        controls=W.QVBoxLayout()
        lay.addLayout(controls)
        controls.addWidget(W.QLabel(w.t('Pattern/شكل الشقوق')))
        self.styleBox=W.QComboBox()
        self.styleBox.setMinimumWidth(194)
        for name,key in zip(labels,H.PATTERNS):self.styleBox.addItem(w.t(name),key)
        config=H.settings(o)
        self.styleBox.setCurrentIndex(H.PATTERNS.index(config[0]))
        controls.addWidget(self.styleBox)
        self.fields=[]
        for label,value in zip(['Row pitch/المسافة بين مراكز الصفوف','Slot length/طول الشق',
                                'Wood bridge/الخشب بين الشقوق','Edge margin/هامش الحواف'],config[1:]):
            controls.addWidget(W.QLabel(w.t(label)))
            spin=w.spin(value,.01)
            spin.setSuffix(' mm')
            spin.setSingleStep(.25)
            self.fields.append(spin)
            controls.addWidget(spin)
        controls.addStretch()
        self.apply=w.button(controls,'Apply/تطبيق',self.commit,'action')
        self.cancel=w.button(controls,'Cancel/إلغاء',self.reject)
        panel=W.QVBoxLayout()
        lay.addLayout(panel,1)
        zone=H.zone(o)
        head=W.QLabel(w.t('FLAT STRIP/شريط الثنية مفرود')+'    •    %.2f mm    |    Kerf %.3f mm'%(2*zone[0],zone[3]))
        head.setStyleSheet('color:#65dfca;font-weight:600;padding:8px')
        panel.addWidget(head)
        self.strip=Strip(zone)
        panel.addWidget(self.strip,1)
        self.info=W.QLabel()
        self.info.setWordWrap(True)
        panel.addWidget(self.info)
        note=W.QLabel(w.t('Open laser paths • Test on a sample before production/مسارات ليزر مفتوحة • جرّب على عينة قبل الإنتاج'))
        note.setWordWrap(True)
        note.setStyleSheet('color:#ffc982;padding:6px')
        panel.addWidget(note)
        for spin in self.fields:spin.valueChanged.connect(self.preview)
        self.styleBox.currentIndexChanged.connect(self.preview)
        self.preview()
    def config(self):
        return (self.styleBox.currentData(),*(s.value() for s in self.fields))
    def preview(self,*_):
        for s in self.fields:s.setEnabled(self.styleBox.currentIndex()!=0)
        try:
            self.strip.lines=H.generate(self.strip.zone,self.config())
            length=sum(math.dist(a,b) for line in self.strip.lines for a,b in zip(line,line[1:]))
            self.info.setText(self.w.t('Paths/المسارات')+'   %d    •    '%len(self.strip.lines)+self.w.t('Cut length/طول القص')+'   %.1f mm'%length)
            self.apply.setEnabled(True)
        except ValueError as exc:
            self.strip.lines=[]
            self.info.setText(str(exc))
            self.apply.setEnabled(False)
        self.strip.update()
    def commit(self):
        H.apply(self.o,self.config())
        self.accept()

def edit(w):
    o=w.item()
    if o not in B.features(w.d):raise ValueError(w.t('Select a bend in the tree/اختار ثنية من الشجرة'))
    dlg=Editor(w,o)
    try:
        if dlg.exec():w.changed(o)
    finally:dlg.deleteLater()
