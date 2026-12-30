"""Arrange independent profiles at their sketch origins before extrusion."""
import json
from PySide6 import QtWidgets as W, QtCore as C, QtGui as G
import vector_panels as P
import workspace_ui


class Coordinate(W.QLineEdit):
    def __init__(self,value):
        super().__init__()
        validator=G.QDoubleValidator(-1e6,1e6,6,self)
        validator.setNotation(G.QDoubleValidator.StandardNotation)
        validator.setLocale(C.QLocale.c())
        self.setValidator(validator)
        self.setLayoutDirection(C.Qt.LeftToRight)
        self.setText(f'{value:.6f}'.rstrip('0').rstrip('.'))

    def value(self):
        return float(self.text())


def icon(data):
    image=G.QPixmap(100,88)
    image.fill(C.Qt.transparent)
    w,h=data['width'],data['height']
    scale=min(94/w,82/h)
    path=G.QPainterPath()
    for row in data['paths']:
        for i,(x,y) in enumerate(row['points']):
            (path.lineTo if i else path.moveTo)(50+x*w*scale,44-y*h*scale)
        path.closeSubpath()
    painter=G.QPainter(image)
    painter.setRenderHint(G.QPainter.Antialiasing)
    painter.fillPath(path,G.QColor('#e5bc82'))
    painter.end()
    return G.QIcon(image)


class Panels(W.QDialog):
    def __init__(self,w,parts,edit=None):
        super().__init__(w)
        t=w.t
        self.setWindowTitle(t('Place panel/موضع اللوح' if edit else 'Panels from drawing/ألواح من رسم'))
        self.resize(925,340 if edit else 570)
        lay=workspace_ui.tool_layout(self,'Extrude')
        lay.addWidget(W.QLabel(t('XYZ = centre of the profile bounds on the sketch plane · XY → +Z, XZ → −Y, YZ → +X/الإحداثيات لمركز حدود الرسم على مستوى الاسكتش · XY → +Z, XZ → −Y, YZ → +X')))
        if not edit:
            row=W.QHBoxLayout()
            lay.addLayout(row)
            self.thickness=w.spin(3,.01)
            self.wood=W.QCheckBox(t('Birch/خشب بتولا'))
            row.addWidget(W.QLabel(t('Thickness · mm/سمك · مم')))
            row.addWidget(self.thickness)
            row.addWidget(self.wood)
            row.addStretch()
            row.addWidget(W.QLabel(str(len(parts))+t(' closed profiles/ محيط خارجي')))
        table=W.QTableWidget(len(parts),7)
        table.setHorizontalHeaderLabels([t('Size/المقاس'),t('Part/قطعة'),t('Plane/مستوى'),'X','Y','Z','°'])
        table.setIconSize(C.QSize(50,44))
        table.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(0,W.QHeaderView.ResizeToContents)
        lay.addWidget(table,1)
        self.rows=[]
        for i,data in enumerate(parts):
            table.setRowHeight(i,54)
            table.setItem(i,0,W.QTableWidgetItem(icon(data),'%.2f × %.2f'%(data['width'],data['height'])))
            label=W.QLineEdit(edit.Label if edit else 'Panel %02d'%(i+1))
            label.setReadOnly(bool(edit))
            plane=W.QComboBox()
            plane.addItems(['XY','XZ','YZ'])
            plane.setCurrentText(edit.VectorPlane if edit else 'XY')
            table.setCellWidget(i,1,label)
            table.setCellWidget(i,2,plane)
            coords=P.M.plane_frame(plane.currentText()).multVec(P.A.Vector(data['x'],data['y'],edit.PlaneOffset if edit else 0))
            fields=[]
            for j,value in enumerate([*coords,data['angle']]):
                field=Coordinate(value)
                table.setCellWidget(i,j+3,field)
                fields.append(field)
            self.rows.append((data,label,plane,fields))
        row=W.QHBoxLayout()
        lay.addLayout(row)
        self.ok=w.button(row,'Apply/تطبيق',self.accept,'action')
        w.button(row,'Cancel/إلغاء',self.reject)
        for _,_,_,fields in self.rows:
            for field in fields:field.textChanged.connect(self.check)
        self.check()

    def check(self):
        self.ok.setEnabled(all(f.hasAcceptableInput() for _,_,_,fields in self.rows for f in fields))

    def values(self):
        return [(data,label.text(),plane.currentText(),tuple(f.value() for f in fields[:3]),fields[3].value())
                for data,label,plane,fields in self.rows]


def show(w,edit=None):
    if edit:
        parts=[json.loads(edit.VectorData)]
    else:
        name=W.QFileDialog.getOpenFileName(w,'DXF · SVG','','Profiles (*.svg *.dxf *.SVG *.DXF)')[0]
        if not name:return
        parts=P.read(name)
    dlg=Panels(w,parts,edit)
    try:
        if dlg.exec():
            W.QApplication.setOverrideCursor(C.Qt.WaitCursor)
            try:
                if edit:
                    P.relocate(edit,*dlg.values()[0][2:])
                    target=edit
                else:
                    target=P.make(w.d,dlg.values(),dlg.thickness.value(),dlg.wood.isChecked())[-1]
                w.changed(target)
                w.v.view('iso')
            finally:W.QApplication.restoreOverrideCursor()
    finally:dlg.deleteLater()
