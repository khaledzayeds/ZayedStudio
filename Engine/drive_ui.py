"""Edit and test a bounded joint on a Zayed assembly branch."""
from contextlib import ExitStack
from PySide6 import QtCore as C, QtWidgets as W
import face_mate as F
import joint_drive as D
from feature_panel import PickPanel
import drive_drag
import Part


class Drive(PickPanel):
    def __init__(self, w, mate):
        super().__init__(w)
        self.w, self.mate = w, mate
        self.session = ExitStack()
        self.doc = None
        moving = D.branch(mate)
        self.targets = [o for o in moving if D.driven(o)]
        self.stationary = [o for o in w.visible_objects(w.d) if o not in moving and o.Shape.Solids]
        t = w.t
        layout=self.setup('Drive joint/تحريك المفصل')
        layout.addWidget(W.QLabel(mate.Label))
        self.kind = W.QComboBox()
        layout.addWidget(self.kind)
        kind, limits = D.settings(mate)
        if F.axial(mate):
            self.kind.addItem(t('Cylindrical/أسطواني'), 'Cylindrical')
            self.kind.addItem(t('Revolute/دوراني'), 'Revolute')
        self.kind.addItem(t('Slider/انزلاقي'), 'Slider')
        self.kind.setCurrentIndex(self.kind.findData(kind))
        hint = W.QLabel(t('Drag moving part to slide · Shift + drag to rotate. Revolute rotates with drag./اسحب القطعة للإزاحة ومع Shift للدوران. المفصل الدوراني بالسحب مباشرة.'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.values, self.limits, self.bars = [], [], []
        for i, label in enumerate(('Rotation · °/الدوران · °', 'Travel · mm/الإزاحة · مم')):
            layout.addWidget(W.QLabel(t(label)))
            grid = W.QGridLayout()
            layout.addLayout(grid)
            current = (mate.Twist, mate.Gap)[i]
            for j, (caption, value) in enumerate(zip(('Min/أقل', 'Position/الوضع', 'Max/أقصى'),
                                                    (limits[2*i], current, limits[2*i+1]))):
                field = w.spin(value, 0 if i and not F.axial(mate) else -1e6)
                field.setKeyboardTracking(False)
                field.setMinimumWidth(0)
                field.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
                grid.addWidget(W.QLabel(t(caption)), 0, j)
                grid.addWidget(field, 1, j)
                (self.values if j == 1 else self.limits).append(field)
                field.valueChanged.connect(self.refresh)
            bar = W.QSlider(C.Qt.Horizontal)
            bar.setRange(0, 1000)
            layout.addWidget(bar)
            bar.valueChanged.connect(lambda value, i=i: self.slide(i, value))
            self.bars.append(bar)
        self.other = W.QComboBox()
        self.other.addItem(t('No second drive/بدون حركة إضافية'))
        if len(self.targets)>1:
            layout.addWidget(self.other)
            for child in self.targets[1:]:
                self.other.addItem(child.Label+' · '+child.Name)
            row = W.QHBoxLayout()
            layout.addLayout(row)
            self.second = [w.spin(0,angle=True),w.spin(0)]
            self.second[1].setSuffix(' mm')
            for field in self.second:
                field.setEnabled(False)
                field.setKeyboardTracking(False)
                row.addWidget(field)
                field.valueChanged.connect(self.refresh)
            self.other.currentIndexChanged.connect(self.select_second)
        self.kind.currentIndexChanged.connect(self.reset)
        self.surface = drive_drag.Surface(self)

    def preview(self):
        self.reset()

    def eventFilter(self,obj,event):
        if super().eventFilter(obj,event):return True
        return self.surface.route(event) if obj is self.input else False

    def select_second(self, index):
        child = self.targets[index]
        kind, limits = D.settings(child)
        for i, field in enumerate(self.second):
            with C.QSignalBlocker(field):
                field.setRange(*limits[2*i:2*i+2])
                field.setValue((child.Twist,child.Gap)[i])
                field.setEnabled(bool(index) and kind!=('Slider','Revolute')[i])
        self.refresh()

    def slide(self, i, tick):
        lo, hi = [x.value() for x in self.limits[2*i:2*i+2]]
        self.values[i].setValue(lo + (hi-lo)*tick/1000)

    def reset(self):
        self.doc = None
        self.session.close()
        self.ok.setEnabled(False)
        self.w.v.showResult()
        kind = self.kind.currentData()
        for i, locked in enumerate((kind == 'Slider', kind == 'Revolute')):
            if locked:
                self.values[i].setValue((self.mate.Twist, self.mate.Gap)[i])
            for field in [self.values[i], self.bars[i], *self.limits[2*i:2*i+2]]:
                field.setEnabled(not locked)
        try:
            self.doc = self.session.enter_context(D.session(self.mate, kind))
            self.refresh()
        except Exception as exc:
            self.info.setText(str(exc))

    def refresh(self):
        if self.doc is None:
            return
        self.ok.setEnabled(False)
        self.callouts.clear()
        limits = [x.value() for x in self.limits]
        for i, bar in enumerate(self.bars):
            lo, hi = limits[2*i:2*i+2]
            with C.QSignalBlocker(bar):
                bar.setValue(round(1000*(self.values[i].value()-lo)/(hi-lo)) if hi > lo else 0)
        try:
            self.args = (self.mate, self.kind.currentData(), limits, *[x.value() for x in self.values])
            index = self.other.currentIndex()
            self.extra = (self.targets[index],*[f.value() for f in self.second]) if index else None
            shapes = D.preview(self.doc, *self.args, self.extra)
            self.poses = [(obj, shape.Placement) for obj, shape in shapes]
            self.w.v.showResult(Part.makeCompound([s for _,s in shapes]), [o.Name for o,_ in shapes])
            D.check_position(shapes, self.stationary, self.extra)
            self.info.setText(self.w.t('Clear at this position · moving parts/الوضع الحالي بلا تداخل · قطع متحركة')+' '+str(len(shapes)))
            center=shapes[0][1].BoundBox.Center
            self.dimension(center,'Angle',self.values[0],100,80)
            self.dimension(center,'Travel',self.values[1],100,-80)
            self.w.v.draw()
            self.ok.setEnabled(True)
        except Exception as exc:
            self.w.v.showResult()
            self.info.setText(str(exc))

    def commit(self):
        self.refresh()
        if self.ok.isEnabled():
            try:
                D.check_path(self.doc,self.args,self.stationary,self.extra)
            except Exception as exc:
                self.info.setText(str(exc))
                self.ok.setEnabled(False)
                return
            super().accept()


def show(w):
    mate = w.item()
    if not D.driven(mate):
        raise ValueError(w.t('Select a mate in the tree/اختار علاقة تركيب من الشجرة'))
    if w.v.mode or w.v.solidPreview or w.pencil.active:
        raise ValueError(w.t('Finish the current tool first/أنه العملية الحالية أولاً'))
    dlg = Drive(w, mate)
    try:accepted=dlg.exec()
    finally:dlg.session.close()
    if accepted:
        D.commit(*dlg.args, dlg.poses, dlg.stationary, dlg.extra)
        w.changed(mate)
        w.ribbon(6)
