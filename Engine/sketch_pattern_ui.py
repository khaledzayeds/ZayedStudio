"""Live pattern preview in the sketch's own plane."""
from PySide6 import QtWidgets as W, QtCore as C
import model as M, sketch_shapes as S
from studio_view import strokes

def editor(w,kind,old=None):
    s=w.item()
    if not s or s.TypeId!=M.SK:raise ValueError(w.t('Open a sketch first/افتح اسكتش الأول'))
    from part_refs import sketch_frame
    frame=sketch_frame(s)
    v=w.v
    selected=list(v.notes.selected)
    if not old and len(selected)==1:old=S.pattern_for(s,selected[0])
    if old:
        ids=S.lookup(s)
        selected=[ids[k] for k in old['source']]
        kind=old['params']['kind']
    if not selected:raise ValueError(w.t('Select geometry first, Ctrl for more/اختار عناصر الرسم الأول، Ctrl لأكتر من عنصر'))
    circular=kind=='Circular'
    params=old['params'] if old else dict(count=6 if circular else 3,x=0 if circular else 25,y=0,angle=360)
    dlg=W.QDialog(w)
    dlg.setWindowTitle(w.t('Circular pattern/تكرار دائري' if circular else 'Linear pattern/تكرار خطي'))
    from workspace_ui import tool_layout
    form=tool_layout(dlg,'Circular' if circular else 'Linear',W.QFormLayout)
    count=W.QSpinBox()
    count.setRange(2,128)
    count.setValue(params['count'])
    form.addRow(w.t('Count incl. original/العدد شامل الأصل'),count)
    x=w.spin(params['x']);y=w.spin(params['y'])
    angle=w.spin(params['angle'],-360,True)
    angle.setMaximum(360)
    form.addRow(w.t('Center X/مركز X' if circular else 'Step X/خطوة X'),x)
    form.addRow(w.t('Center Y/مركز Y' if circular else 'Step Y/خطوة Y'),y)
    if circular:form.addRow(w.t('Sweep/الزاوية الكلية'),angle)
    note=W.QLabel()
    note.setWordWrap(True)
    form.addRow(note)
    buttons=W.QDialogButtonBox(W.QDialogButtonBox.Ok|W.QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    if old:
        release=buttons.addButton(w.t('Dissolve/فك التكرار'),W.QDialogButtonBox.ActionRole)
        release.clicked.connect(lambda:dlg.done(2))
    form.addRow(buttons)
    actor=None
    camera=v.cam.NewInstance()
    camera.DeepCopy(v.cam)
    applied=False
    def values():return dict(kind=kind,count=count.value(),x=x.value(),y=y.value(),angle=angle.value())
    def clear():
        nonlocal actor
        if actor is not None:v.r.RemoveActor(actor);actor=None
    def preview():
        nonlocal actor
        clear()
        try:
            paths=[[tuple(frame.multVec(p)) for p in g.toShape().discretize(Deflection=.12)]
                   for g in S.generate(s.Geometry,selected,**values())]
            actor=strokes(paths,(1,.67,.16))
            actor.GetProperty().SetLineWidth(3)
            actor.PickableOff()
            v.r.AddActor(actor)
            bounds=actor.GetBounds()
            v.r.ResetCamera(tuple((min if i%2==0 else max)(v.bounds[i],bounds[i]) for i in range(6)))
            note.setText(w.t('Amber shows new copies/البرتقالي معاينة النسخ الجديدة'))
            buttons.button(W.QDialogButtonBox.Ok).setEnabled(True)
        except Exception as err:
            note.setText(str(err))
            buttons.button(W.QDialogButtonBox.Ok).setEnabled(False)
        v.draw()
    for name,field in zip(('Count','X','Y','Sweep'),(count,x,y,angle)):
        field.setObjectName(name)
        field.setKeyboardTracking(False)
        field.valueChanged.connect(preview)
    try:
        preview()
        dlg.move(w.inspector.mapToGlobal(C.QPoint(0,15)))
        result=dlg.exec()
        if result:
            S.apply(s,selected,values(),old,result==2)
            w.element=selected[0]
            w.changed(s)
            v.view('fit')
            applied=True
    finally:
        clear()
        if not applied:v.cam.DeepCopy(camera)
        dlg.deleteLater()
        v.draw()
