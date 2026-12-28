"""Six-panel experiment. The form edits one App::VarSet, never an independent model."""
from pathlib import Path
import FreeCAD as App
from PySide import QtWidgets as W
import zayed_panels as E

def isbox(doc):
    if doc is None:return False
    return doc.getObject('BoxParameters') is not None and all(doc.getObject(n) is not None for n in E.NAMES)
def show(z):
    doc=z.doc()
    for i,o in enumerate(E.panels(doc)):
        if o.ViewObject.Proxy is None:o.ViewObject.Proxy=0
        o.ViewObject.ShapeColor=[(.75,.48,.22),(.92,.67,.37),(.98,.82,.54)][i//2]
        o.ViewObject.Visibility=True
    z.ribbon(13)
    z.sync()
    z.iso()
def apply(z):
    doc=z.doc()
    if not isbox(doc):return
    p=doc.BoxParameters
    doc.openTransaction('Box parameters')
    try:
        for name,w in z.boxInputs.items():
            setattr(p,name,w.value())
        doc.recompute()
        list(E.contours(doc))
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        doc.recompute()
        z.sync()
        raise
    z.sync()
    z.fit()
def save_dxf(z):
    doc=z.doc()
    if any(abs(w.value()-getattr(doc.BoxParameters,k).Value)>1e-6 for k,w in z.boxInputs.items()):
        raise ValueError(z.t('Apply changes first/طبّق التعديلات الأول'))
    path=W.QFileDialog.getSaveFileName(z.win,'DXF','Box.dxf','DXF (*.dxf)')[0]
    if path:
        if not path.lower().endswith('.dxf'):path+='.dxf'
        E.export(doc,path)
        z.win.statusBar().showMessage(path,7000)
def populate(z,top):
    doc=z.doc()
    p=doc.BoxParameters
    fields=z.fields
    top.setText(0,doc.Label)
    W.QTreeWidgetItem(top,[z.t('Box parameters/متغيرات العلبة')])
    for i,n in enumerate(('Left/يسار','Right/يمين','Front/أمام','Back/خلف','Bottom/قاعدة','Top/غطاء')):
        W.QTreeWidgetItem(top,['▣   '+z.t(n)])
    z.tree.expandAll()
    from studio import clear,text
    clear(fields)
    fields.addWidget(text(z.t('Finger box • mm/علبة تعشيق • مم'),'#69e4ce'))
    z.boxInputs={}
    for k,label in [('Width','Outside width/العرض الخارجي'),('Thickness','Thickness/السُمك'),('Kerf','Kerf on export/عرض القطع عند التصدير')]:
        fields.addWidget(text(z.t(label)))
        w=z.spin(getattr(p,k).Value,0 if k=='Kerf' else .001)
        z.boxInputs[k]=w
        fields.addWidget(w)
    z.boxApply=z.button('Apply/تطبيق',lambda:apply(z),True)
    fields.addWidget(z.boxApply)
    fields.addWidget(z.button('Export DXF/تصدير DXF',lambda:save_dxf(z)))
    hint=text(z.t('Depth 120 • height 90 mm. Compensation included in DXF only./عمق 120 • ارتفاع 90 مم. التعويض محسوب في DXF فقط.'))
    hint.setWordWrap(True)
    fields.addWidget(hint)
    fields.addStretch()
