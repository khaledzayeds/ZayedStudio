"""One compact command row. Each entry routes to the existing command factory."""
from PySide6 import QtCore as C,QtWidgets as W
import workspace_ui as UI
import mate_rules
from studio_catalog import SPACES
Q=C.Qt

# Title, source pages for More, primary actions. A page can also be a submenu.
DESIGN=[
 ('Sketch/اسكتش',[1],[(1,k) for k in ('Sketch','Line','Rectangle','Circle','Arc','Trim','Smart Dimension')]),
 ('Features/عمليات',[0,7,3,2,14,17],[(0,k) for k in ('Extrude','Cut','Fillet','Mirror')]+[(7,'New body')]),
 ('Wood & Decor/الخشب والزخرفة',[4,8],[(0,'Wood Base'),(4,'Artwork'),(0,'Import Vector')])]
SKETCH=[
 ('Sketch/اسكتش',[1],[(1,k) for k in ('Line','Rectangle','Circle','Arc','Spline','Bezier','Trim','Offset')]),
 ('Constrain/القيود',[],[(1,k) for k in ('Smart Dimension','Relations','Snap','Construction')]),
 ('Edit/تعديل',[],[(1,k) for k in ('Normal','Extrude','Finish','Cancel')])]
ASSEMBLY=[
 ('Components/المكوّنات',[6],[(6,k) for k in ('Insert part','Move component','Fix or float','Rigid link')]),
 ('Mates & Joinery/العلاقات والتعشيق',[6],[(6,k) for k in ('Mate faces','Link dimensions','Slot mate','Concentric','Smart Joinery')]),
 ('Review/المراجعة',[6],[(6,k) for k in ('Interference','Explode')])]
MATES={key for _,key in ASSEMBLY[1][2]}|{label.split('/')[0] for label in mate_rules.LABELS.values()}|{'Drive joint','Joint preview','Cross lap','Batch joints'}
REVIEW={'Assembly status','Assembly sequence','Interference','Explode','Assemble','Hide component','Transparent','Isolate','Show all','Insertion check'}
def assembly_group(key):
    return ASSEMBLY[1 if key in MATES else 2 if key in REVIEW else 0][0]

ROWS={0:DESIGN,1:ASSEMBLY,2:[],3:[('Layout/التوزيع',[],[(5,'Prepare for laser')])],
      4:[('Laser/الليزر',[],[(5,'Prepare for laser'),(5,'DXF')]),
         ('Exchange/تبادل الملفات',[],[(5,k) for k in ('STEP','STL','Blender .blend')]),
         ('Estimate/التقدير',[],[(4,'Cost')])]}
SHORT={'Sketch':'New Sketch/اسكتش جديد','Rectangle':'Rectangle/مستطيل','Cut':'Extruded Cut/قطع بالبثق',
       'Import Vector':'Import/استيراد','Insert part':'Insert/إدراج','Prepare for laser':'Laser setup/تجهيز الليزر',
       'Link dimensions':'Link dims/ربط الأبعاد','Smart Joinery':'Joinery/تعشيق ذكي','Rigid link':'Rigid/ربط ثابت',
       'Mate faces':'Mate faces/ربط وجهين','Slot mate':'Slot mate/ربط فتحة','Interference':'Interference/التداخل',
       'Construction':'Construction/إنشائي','New body':'New body/جسم جديد','Blender .blend':'Blender'}

SKETCH_GROUPS={
    'Sketch tools/أدوات الاسكتش':('Sketch','Line','Rectangle','Circle','Arc','Spline','Bezier','Snap','Convert entities'),
    'Relations/العلاقات':('Relations','Horizontal','Vertical','Coincident','Equal','Concentric','Parallel','Tangent','Perpendicular','Symmetry','Fix','Link holes'),
    'Dimensions/الأبعاد':('Smart Dimension','Separation','Gap','Angle'),
    'Edit/تعديل':('Modify','Construction','Delete selection','Fillet','Chamfer','Extend','Mirror','Offset','Trim','Back'),
    'Pattern/تكرار':('Linear Pattern','Circular Pattern'),
    'References/المراجع':('Picture','Import Vector','Artwork'),
    'Session/الجلسة':('Normal','Extrude','Finish','Cancel'),
}
CATEGORY={k:title for title,keys in SKETCH_GROUPS.items() for k in keys}
EXPORT={'Prepare for laser','STEP','STL','DXF','Cost'}

def arrange(w,tabs,run_key):
    stage=next(i for i,(_,pages) in enumerate(SPACES) if w.tab in pages)
    groups=ROWS[stage]
    if w.tab==1:
        title,pages,actions=SKETCH[0]
        primary=actions if w.editing() else [(1,'Sketch'),*actions]
        groups=[(title,pages,primary),*SKETCH[1:]]
    width=w.screen().availableGeometry().width()
    if width<1300 and stage in (0,1):
        # Overflow goes to the source page's More, including the sketch editor.
        hide={'Mirror','Fillet','Bezier','Spline','Offset','Normal','Slot mate','Rigid link'}
        if width<1160:hide.update(('Arc','Trim','Artwork','Construction','Snap','Concentric','Link dimensions'))
        if width<1000:hide.update(('Circle','Import Vector','Relations','Fix or float','Extrude' if w.tab==1 else ''))
        groups=[(title,pages,[(i,k) for i,k in entries if k not in hide]) for title,pages,entries in groups]
    w.rowGroups=[]
    w.rowTools={}
    w.moreMenus=[]
    # Keep hidden actions owned until the next ribbon rebuild.
    pool=W.QWidget()
    w.actions.addWidget(pool)
    pool.hide()
    for b in w.buttons.values():
        b.setParent(pool)
    specs={}
    def commands(i):
        if i not in specs:specs[i]=w.commandSpecs(i)
        return specs[i]
    def run(i,key):
        if stage==3:
            import flat_ui
            return flat_ui.show(w,nesting=True)
        if i==w.tab and key in w.buttons:w.buttons[key].click()
        else:run_key(w,i,key)
    if not groups:
        label=W.QLabel(w.t('Slicing is in development. Continue with Design or Assembly./الشرائح قيد التطوير. تابع التصميم أو التجميع.'))
        label.setAlignment(Q.AlignCenter)
        w.actions.addWidget(label)
        return
    w.actions.addStretch()
    if w.tab==1:
        w.planes.setFixedWidth(max(82,w.planes.sizeHint().width()+6))
        w.actions.addWidget(w.planes)
    shown={pair for _,_,entries in groups for pair in entries}
    for title,pages,entries in groups:
        panel=W.QFrame()
        panel.setObjectName('toolGroup')
        w.actions.addWidget(panel)
        w.rowGroups.append(panel)
        col=W.QVBoxLayout(panel)
        col.setContentsMargins(5,0,5,0);col.setSpacing(0)
        row=W.QHBoxLayout();row.setSpacing(1)
        col.addLayout(row)
        caption=W.QLabel(w.t(title))
        caption.setAlignment(Q.AlignCenter)
        caption.setStyleSheet('color:#94adbf;font-size:12px')
        col.addWidget(caption)
        def style(b,key):
            if key:b.setIcon(UI.icon(key,'#47ddc6'))
            b.setToolButtonStyle(Q.ToolButtonTextUnderIcon)
            b.setIconSize(C.QSize(23,23))
            b.ensurePolished()
            b.setFixedSize(max(55,b.fontMetrics().horizontalAdvance(b.text().replace('&&','&'))+18,b.sizeHint().width()+2),54)
            row.addWidget(b)
        for i,key in entries:
            if key not in commands(i):continue
            label=commands(i)[key][0]
            b=w.buttons.get(key) if i==w.tab else None
            if b is None:b=UI.tool(w,label,lambda i=i,key=key:run(i,key))
            if key in SHORT:b.setText(w.t(SHORT[key]))
            if stage==3:b.setText(w.t('Arrange/توزيع'))
            style(b,key)
            w.rowTools[i,key]=b
        if not pages:continue
        more=W.QToolButton()
        menu=W.QMenu(more)
        for page in pages:
            rest=[(k,label) for k,(label,_) in commands(page).items() if (page,k) not in shown and (page,k)!=(0,'Curves') and k not in EXPORT]
            if page==6:rest=[(k,label) for k,label in rest if assembly_group(k)==title]
            if not rest:continue
            parent=menu if page==pages[0] else menu.addMenu(w.t(tabs[page]))
            submenus={}
            for key,label in rest:
                if page==1:
                    group=CATEGORY.get(key,'Sketch tools/أدوات الاسكتش')
                    if group not in submenus:submenus[group]=menu.addMenu(w.t(group))
                    parent=submenus[group]
                a=parent.addAction(UI.icon(key),w.t(label))
                a.triggered.connect(lambda _,i=page,k=key:run(i,k))
        if menu.isEmpty():
            more.deleteLater()
            continue
        more.setText(w.t('More/المزيد'))
        more.setMenu(menu);more.setPopupMode(W.QToolButton.InstantPopup)
        more.setStyleSheet('QToolButton::menu-indicator{image:none}')
        style(more,None)
        more.setArrowType(Q.DownArrow)
        w.moreMenus.append(menu)
    w.actions.addStretch()
