"""Original command glyphs and light workspace palette."""
from PySide import QtWidgets as W, QtGui as G, QtCore as C
Q=C.Qt
style="""
QWidget#bar,QWidget#panel {background:#f5f7fa;color:#26394e}
QWidget#bar *,QWidget#panel * {font:12px 'Segoe UI';color:#23394d}
QWidget#bar QToolButton,QWidget#bar QPushButton,QWidget#panel QPushButton {background:transparent;border:1px solid transparent;border-radius:3px;padding:3px 5px;min-width:0px}
QWidget#panel QPushButton {background:white;border-color:#c8d2dc;padding:5px}
QWidget#bar QToolButton:hover,QWidget#bar QPushButton:hover,QWidget#panel QPushButton:hover {background:#e0effe;border-color:#8bb4df}
QWidget#bar QToolButton:pressed,QWidget#panel QPushButton:pressed {background:#bed9f8}
QWidget#panel QPushButton[hot="true"] {background:#176bb5;border-color:#176bb5;color:white;font-weight:600}
QWidget#panel QPushButton[hot="true"]:hover {background:#11548d}
QWidget#panel QPushButton:disabled {background:#e2e8ee;color:#8392a2}
QWidget#bar QToolButton[future="true"] {color:#77889b}
QWidget#bar QLabel,QWidget#panel QLabel {background:transparent}
QWidget#bar QLineEdit,QWidget#panel QDoubleSpinBox,QWidget#panel QComboBox,QWidget#panel QComboBox QAbstractItemView {background:white;color:#19334d;border:1px solid #becbd8;border-radius:3px;padding:4px;selection-background-color:#136bac;selection-color:white}
QWidget#panel QTreeWidget {background:white;border:1px solid #d5dfe8;outline:none}
QWidget#panel QTreeWidget::item {height:24px;padding:0px 2px}
QWidget#panel QTreeWidget::item:hover {background:#edf6ff}
QWidget#panel QTreeWidget::item:selected {color:#084f95;background:#d4eaff}
QWidget#bar QScrollArea,QWidget#panel QScrollArea {border:0;background:transparent}
QWidget#bar QScrollBar:horizontal {height:7px;background:#e7ebf1}
QWidget#bar QScrollBar::handle:horizontal {background:#94afc7;min-width:30px}
QWidget#bar QToolButton#tab {background:#e6ebf1;color:#34475a;font-weight:500;border:0;border-radius:0;padding:4px 9px;border-bottom:2px solid transparent}
QWidget#bar QToolButton#tab:hover {background:#d5e6f6}
QWidget#bar QToolButton#tab:checked {background:#f5f7fa;color:#075ea7;font-weight:700;border-bottom:3px solid #1977c4}
QWidget#bar QToolButton::menu-indicator {image:none}
"""
# Dark contour, blue plane and warm construction marks.
paths={
'Extrude':('M3 11L14 5 29 11 18 18Z M3 11V23L18 30V18 M18 30L29 23V11','M18 18L29 11V23L18 30Z','M16 13V1 M12 5L16 1 20 5'),
'Cut':('M3 11L14 5 29 11 18 18Z M3 11V23L18 30V18 M18 30L29 23V11','M3 11L18 18V30L3 23Z','M16 2V15 M12 11L16 15 20 11'),
'Loft':('M8 5Q17 16 3 25 Q15 34 29 25 Q15 16 24 5Z','M8 5C8 1 24 1 24 5S8 9 8 5Z','M4 24Q16 18 28 24'),
'Sweep':('M3 26Q2 4 25 3L29 12Q13 13 13 27Z','M3 25C3 18 13 18 13 25S3 32 3 25Z','M8 23Q8 8 30 7'),
'Revolve':('M7 7Q17 0 25 7L28 24Q15 32 4 24Z','M7 7Q16 14 25 7L28 24Q16 31 4 24Z','M16 1V30 M6 14Q-2 22 15 22Q30 22 28 16 M24 17L28 15 31 19'),
'Move section':('M2 22L12 17 29 22 19 28Z','M2 10L12 5 29 10 19 16Z','M16 25V2 M12 6L16 2 20 6'),
'New Sketch':('M5 4H23V26H5Z M9 9H17 M9 14H13','M10 23L12 17 26 3 30 7 16 21Z','M11 22L16 21 12 17Z'),
'Finish':('M5 4H25V28H5Z','','M8 15L14 22 29 6'),
'Sized box':('M3 24H29V8H3Z','M7 12H25V20H7Z','M3 2V6 M29 2V6 M3 4H29'),
'Sized circle':('M16 3A13 13 0 1 0 16.1 3','M16 8A8 8 0 1 0 16.1 8','M3 29L29 3'),
'Spline 3D':('M3 26C16 29 7 3 29 5','','M2 24H6V28H2Z M24 3H28V7H24Z'),
'Bezier':('M3 26Q5 1 28 6','M3 26L5 3 28 6','M3 26Q5 1 28 6'),
'Polyline 3D':('M3 26L11 8 22 22 29 4','','M9 6H13V10H9Z M20 20H24V24H20Z'),
'Ruled surface':('','M3 9Q15 17 29 3L27 21Q12 31 5 26Z','M10 12L11 26 M19 10V24'),
'Planar face':('','M2 17L13 6 30 14 19 26Z','M7 17L18 22'),
'Single bend':('M3 23V5L14 2V17L29 23 17 29Z','M3 23V5L14 2V17Z','M4 23L14 17'),
'Finger':('M3 10L15 4 29 10 16 17Z M3 10V22L16 29V17','M16 17L29 10V23L16 29Z','M8 13V17H12V15 M16 20H20V24H16'),
'DXF':('M6 3H20L27 10V29H6Z M20 3V10H27','M11 16H21V24H11Z','M2 11H14 M10 7L14 11 10 15'),
'New':('M6 3H20L27 10V29H6Z M20 3V10H27','','M10 19H22 M16 13V25'),
'Save':('M4 4H24L29 9V28H4Z M10 4V13H23V4','M9 18H24V28H9Z','M19 6V10'),
'Open':('M3 25V6H13L16 10H26V16','M3 26L8 13H30L25 26Z',''),
'Undo':('M12 6L3 14 12 21 M4 14C23 10 28 15 27 26','',''),
'Redo':('M20 6L29 14 20 21 M28 14C9 10 4 15 5 26','',''),
}
aliases={'Edit Sketch':'New Sketch','Edit points':'Spline 3D','Loft example':'Loft','Strip DXF':'DXF','Save as':'Save','Fold':'Single bend','Flat pattern':'Planar face','Unfold':'Planar face','Reverse':'Undo','Edit Bend':'New Sketch','Quote':'DXF'}
cache={}
def glyph(n,fallback):
    k=aliases.get(n,n)
    if k not in paths:return fallback
    if k not in cache:
        a,b,c=paths[k]
        svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="64" height="64"><g fill="none" stroke="#194971" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round">'
        if a:svg+='<path d="'+a+'"/>'
        if b:svg+='<path d="'+b+'" fill="#83c3ed"/>'
        if c:svg+='<path d="'+c+'" stroke="#d77710" stroke-width="2.6"/>'
        pix=G.QPixmap()
        if not pix.loadFromData((svg+'</g></svg>').encode(),'SVG'):return fallback
        cache[k]=G.QIcon(pix)
    return cache[k]
