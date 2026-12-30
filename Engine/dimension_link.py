"""Linear driving relationships between existing sketch and feature dimensions."""
import model as M


def fields(d):
    for obj in d.Objects:
        if getattr(obj,'VectorProfile',None) and not obj.Through:
            yield obj,'Depth',obj.Label+' · '+obj.Name+' · Depth',obj.Depth.Value
        if obj.TypeId in (M.PAD,M.CUT) and obj.Type=='Length':
            yield obj,'Length',obj.Label+' · '+obj.Name+' · Length',obj.Length.Value
        elif obj.TypeId==M.SK:
            for i,c in enumerate(obj.Constraints):
                if c.Type in ('Distance','DistanceX','DistanceY','Radius','Diameter') and obj.getDriving(i):
                    path='Constraints.'+c.Name if c.Name else 'Constraints[%d]'%i
                    yield obj,path,obj.Name+' · '+(c.Name or c.Type+' '+str(i+1)),c.Value


def expression(field):
    obj,path,*_=field
    return dict(obj.ExpressionEngine).get(path,'')


def set_link(target, source=None, scale=1, offset=0):
    obj,path,*_=target
    formula=None
    if source:
        parent,key,*_=source
        if parent==obj or parent in obj.InListRecursive or parent.Document!=obj.Document:
            raise ValueError('Circular dependency • ارتباط دائري')
        formula=f'{parent.Name}.{key} * ({scale:.10f}) + ({offset:.10f} mm)'
    with M.transaction(obj.Document,'Link dimension'):
        obj.setExpression(path,formula)
        obj.Document.recompute()
        for b in M.bodies(obj.Document):
            M.check(b)
            M.check_cuts(b)
        if 'Invalid' in obj.State:
            raise ValueError(obj.getStatusString())


def editor(w):
    from PySide6 import QtWidgets as W
    import workspace_ui
    data=list(fields(w.d))
    if not data:
        raise ValueError(w.t('Create a dimension first/أضف مقاس أولاً'))
    dlg=W.QDialog(w)
    dlg.setWindowTitle(w.t('Link dimensions/ربط الأبعاد'))
    lay=workspace_ui.tool_layout(dlg,'Smart Dimension')
    form=W.QFormLayout()
    lay.addLayout(form)
    target,source=W.QComboBox(),W.QComboBox()
    for _,_,label,value in data:
        for box in (target,source):
            box.addItem(f'{label}   {value:g} mm')
    target.setCurrentIndex(next((i for i,r in enumerate(data) if r[0]==w.item()),len(data)-1))
    scale,offset=w.spin(1),w.spin(0)
    for label,box in [('Driven/التابع',target),('Driver/المصدر',source),('Multiply by/معامل',scale),('Add mm/إضافة مم',offset)]:
        form.addRow(w.t(label),box)
    current=W.QLabel()
    lay.addWidget(current)
    result=W.QLabel()
    lay.addWidget(result)
    def refresh():
        key=expression(data[target.currentIndex()])
        current.setText(w.t('Current/الحالي')+'  '+(key or '—'))
        unlink.setEnabled(bool(key))
        result.setText('= %.4f mm'%(data[source.currentIndex()][3]*scale.value()+offset.value()))
    def apply(remove):
        item=data[target.currentIndex()]
        set_link(item,None if remove else data[source.currentIndex()],scale.value(),offset.value())
        dlg.accept()
        w.changed(item[0])
    w.button(lay,'Apply/تطبيق',lambda:apply(False),'action')
    unlink=w.button(lay,'Unlink/فك الربط',lambda:apply(True))
    w.button(lay,'Cancel/إلغاء',dlg.reject)
    for box in (source,target):box.currentIndexChanged.connect(refresh)
    for box in (scale,offset):box.valueChanged.connect(refresh)
    refresh()
    dlg.exec()
    dlg.deleteLater()
