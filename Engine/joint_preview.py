"""Temporary two-body motion previews in the Zayed Studio viewport."""
from contextlib import ExitStack
from PySide6 import QtCore as C, QtWidgets as W
import joint_lab as lab
import face_mate as mates
import workspace_ui


class Motion(W.QDialog):
    def __init__(self, w):
        super().__init__(w)
        self.w = w
        self.session = ExitStack()
        self.doc = None
        t = w.t
        self.setWindowTitle(t('Joint preview/معاينة الحركة'))
        self.setFixedWidth(285)
        layout = workspace_ui.tool_layout(self, 'Joint preview')
        self.choice = W.QComboBox()
        layout.addWidget(self.choice)
        self.mate = w.item()
        if mates.ours(self.mate):
            self.choice.addItem(self.mate.Label, 'Selected')
        for name in ('Wheel/عجلة ومحور', 'Hinge/مفصلة', 'Drawer/درج'):
            self.choice.addItem(t(name), name.split('/')[0])
        self.kind = W.QLabel()
        layout.addWidget(self.kind)
        self.angle = W.QSlider(C.Qt.Horizontal)
        self.travel = W.QSlider(C.Qt.Horizontal)
        self.angle.setRange(-150, 150)
        self.travel.setRange(-50, 50)
        self.labels = []
        for control in (self.angle, self.travel):
            label = W.QLabel()
            self.labels.append(label)
            layout.addWidget(label)
            layout.addWidget(control)
            control.valueChanged.connect(self.refresh)
        self.info = W.QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        w.button(layout, 'Close/إغلاق', self.reject)
        self.choice.currentIndexChanged.connect(self.reset)

    def reset(self):
        self.doc = None
        self.session.close()
        self.w.v.showResult()
        self.angle.setValue(0)
        self.travel.setValue(0)
        try:
            case = self.choice.currentData()
            if case == 'Selected':
                base, _ = mates.links(self.mate)
                axial = mates.axial(self.mate)
                frame, _ = mates.reference(*base, axial)
                args = base[0].Shape, self.mate.Shape, frame, 'Cylindrical' if axial else 'Slider'
            else:
                args = lab.example(case)
            kind = args[-1]
            self.kind.setText(kind)
            self.angle.setEnabled(kind != 'Slider')
            self.travel.setEnabled(kind != 'Revolute')
            self.travel.setRange(0 if case == 'Drawer' else -50, 50)
            self.doc = self.session.enter_context(lab.trial(*args))
            self.refresh()
            if case != 'Selected':
                self.w.v.bounds = (-60, 100, -50, 50, -55, 55)
            else:
                self.w.v.bounds = self.bounds
            self.w.v.view('iso')
        except Exception as exc:
            self.info.setText(str(exc))

    def refresh(self):
        if self.doc is None:
            return
        v = self.w.v
        angle, travel = self.angle.value(), self.travel.value()
        self.labels[0].setText(self.w.t('Rotation/دوران') + f'  {angle}°')
        self.labels[1].setText(self.w.t('Travel/إزاحة') + f'  {travel} mm')
        try:
            moving = lab.solve(self.doc, angle, travel)
            pair = lab.Part.makeCompound([self.doc.Anchor.Shape, moving])
            v.showResult(pair, set(v.items.values()))
            self.info.setText(self.w.t('Temporary pair only · no collision check/معاينة مؤقتة لقطعتين بدون فحص التداخل'))
        except Exception as exc:
            v.showResult()
            self.info.setText(str(exc))


def show(w):
    v = w.v
    if v.mode or v.solidPreview or w.pencil.active:
        raise ValueError(w.t('Finish the current tool first/أنه العملية الحالية أولاً'))
    dlg = Motion(w)
    dlg.bounds = v.bounds
    camera = v.cam.NewInstance()
    camera.DeepCopy(v.cam)
    dlg.move(w.mapToGlobal(C.QPoint(w.width()-305, 100)))
    try:
        dlg.reset()
        dlg.exec()
    finally:
        dlg.session.close()
        v.bounds = dlg.bounds
        v.cam.DeepCopy(camera)
        v.showResult()
        dlg.deleteLater()
