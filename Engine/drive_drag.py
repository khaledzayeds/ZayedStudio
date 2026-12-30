"""Route viewport drags to the modal drive editor without editing the document."""
from PySide6 import QtCore as C, QtWidgets as W, QtGui as G
from vtkmodules.vtkRenderingCore import vtkCellPicker
import face_mate as F

Q = C.Qt


class Surface(W.QWidget):
    def __init__(self, editor):
        super().__init__(editor, Q.Tool | Q.FramelessWindowHint | Q.WindowDoesNotAcceptFocus)
        self.setAttribute(Q.WA_TranslucentBackground)
        self.setAttribute(Q.WA_ShowWithoutActivating)
        self.editor = editor
        self.view = editor.w.v
        self.start = None
        base, _ = F.links(editor.mate)
        frame, _ = F.reference(*base, F.axial(editor.mate))
        self.axis = frame.Rotation.multVec(F.V(0,0,1))

    def fit(self):
        pos = self.view.mapToGlobal(C.QPoint())
        width = min(self.view.width(), self.editor.frameGeometry().left()-pos.x())
        self.setGeometry(pos.x(),pos.y(),max(1,width),self.view.height())

    def paintEvent(self, event):
        # Nonzero alpha keeps the glass surface hit-testable on Windows.
        p = G.QPainter(self)
        p.fillRect(self.rect(), G.QColor(0,0,0,1))
        p.end()

    def mousePressEvent(self, event):
        v = self.view
        if event.button()!=Q.LeftButton or not v.solidPreview:
            return
        actor = v.solidPreview[0]
        picker = vtkCellPicker()
        picker.SetTolerance(.001)
        actor.PickableOn()
        try:
            picker.Pick(*v.xy(event.position()),0,v.r)
            if picker.GetActor()!=actor:
                return
        finally:
            actor.PickableOff()
        self.start = event.position()
        self.initial = [f.value() for f in self.editor.values]
        self.turn = self.editor.kind.currentData()=='Revolute' or (
            self.editor.kind.currentData()=='Cylindrical' and bool(event.modifiers() & Q.ShiftModifier))
        self.setCursor(Q.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self.start is None:
            return
        p = event.position()
        i = 0 if self.turn else 1
        if self.turn:
            delta = (p.x()-self.start.x())*.5
        else:
            diff = F.V(*self.view.world(p))-F.V(*self.view.world(self.start))
            direction = F.V(*self.view.cam.GetDirectionOfProjection())
            scale = 1-self.axis.dot(direction)**2
            delta = diff.dot(self.axis)/scale if scale>.03 else (self.start.y()-p.y())*.2
        lo, hi = [f.value() for f in self.editor.limits[2*i:2*i+2]]
        self.editor.values[i].setValue(max(lo,min(hi,self.initial[i]+delta)))

    def mouseReleaseEvent(self, event):
        if self.start is not None:
            self.mouseMoveEvent(event)
            self.start = None
            self.unsetCursor()
