"""Selection-aware actions. The sketch solver validates each change in a transaction."""
import Part
from PySide6 import QtWidgets as W
import sketch_ops as X

TITLES={
    'Horizontal':'Horizontal/أفقي','Vertical':'Vertical/رأسي','Parallel':'Parallel/توازي',
    'Perpendicular':'Perpendicular/تعامد','Equal':'Equal/تساوي','Tangent':'Tangent/تماس',
    'Coincident':'Coincident/تطابق','Concentric':'Concentric/متحد المركز',
    'Fix':'Fix/تثبيت','Release':'Release/تحرير'}

def choices(s,selection):
    if not 1<=len(selection)<=2:return []
    ids=list(selection)
    geometry=[s.Geometry[i] for i in ids]
    lines=all(isinstance(g,Part.LineSegment) for g in geometry)
    rounds=all(isinstance(g,(Part.Circle,Part.ArcOfCircle)) for g in geometry)
    if any(isinstance(g,Part.BSplineCurve) for g in geometry):return []
    if len(ids)==1:
        existing={c.Type for c in s.Constraints if c.First==ids[0]}
        if 'Block' in existing:return ['Release']
        if not s.DoF:return []
        return (['Horizontal','Vertical'] if lines and not existing.intersection(('Horizontal','Vertical')) else [])+['Fix']
    if not s.DoF:return []
    existing={c.Type for c in s.Constraints if {c.First,c.Second}==set(ids)}
    if all(p in (1,2,3) for p in selection.values()):
        names=['Concentric' if rounds and all(p==3 for p in selection.values()) else 'Coincident']
    elif lines:
        names=['Equal']
        if not existing.intersection(('Parallel','Perpendicular')):names+=['Parallel','Perpendicular']
    elif rounds:names=['Concentric','Equal','Tangent']
    else:names=['Tangent']
    return [k for k in names if k not in existing and not (k=='Concentric' and 'Coincident' in existing)]

def panel(w,s,layout):
    notes=w.v.notes
    selected=dict(notes.selected)
    w.quickRelations={}
    if notes.selection and notes.selection[0]=='Constraint':
        idx=notes.selection[1]
        c=s.Constraints[idx]
        kind='Concentric' if c.Type=='Coincident' and c.FirstPos==c.SecondPos==3 else c.Type
        label=w.t(TITLES.get(kind,kind))
        layout.addWidget(W.QLabel(w.t('Relation/العلاقة')+'  ·  '+label))
        w.button(layout,'Delete relation/حذف العلاقة',w.erase)
        return
    if not selected or notes.linked.intersection(selected):return
    names=choices(s,selected)
    if not names:return
    layout.addWidget(W.QLabel(w.t('Add relation/إضافة علاقة')+'   ·   '+str(len(selected))))
    def apply(key):
        if w.item()!=s or notes.selected!=selected or w.pencil.active:return
        i,*other=selected
        if key in ('Fix','Release'):X.lock(s,i)
        else:X.relation(s,i,other[0] if other else None,key,
                        tuple(selected.values()) if key=='Coincident' else None)
        w.changed(s)
    for n,key in enumerate(names):
        if n%2==0:
            group=W.QWidget()
            row=W.QHBoxLayout(group)
            row.setContentsMargins(0,0,0,0)
            layout.addWidget(group)
        b=w.button(row,TITLES[key],lambda key=key:apply(key))
        b.setMinimumWidth(0)
        w.quickRelations[key]=b
