"""Native solver acceptance. Each seed is deliberately off axis."""
import FreeCAD as A
from pathlib import Path
import sys
import joint_lab as lab
def gui_state():
    gui = sys.modules.get('FreeCADGui')
    # JointObject imports Preferences, which imports the inactive GUI library.
    assert not A.GuiUp and not hasattr(gui, 'getMainWindow')
gui_state()

original = A.newDocument('Unrelated')
for case in ('Wheel', 'Hinge', 'Drawer'):
    fixed, moving, frame, kind = lab.example(case)
    with lab.trial(fixed, moving, frame, kind) as d:
        gui_state()
        for angle, travel in [(0, 0), (35, 10), (-20, 6)]:
            shape = lab.solve(d, angle, travel, 2)
            actual = frame.inverse().multiply(d.Follower.Placement).multiply(d.Motion.Placement2)
            expected = lab.P(lab.V(0, 0, travel if case != 'Hinge' else 0),
                             lab.R(lab.Z, angle if case != 'Drawer' else 0))
            print(case, actual, expected)
            assert actual.isSame(expected, 1e-5)
            assert d.Anchor.Placement.isSame(fixed.Placement, 1e-6)
            assert shape.isValid() and len(shape.Solids) == 1
        file = str(Path(__file__).with_name(case+'30.FCStd'))
        d.saveAs(file)
    assert A.ActiveDocument == original
    saved = A.openDocument(file)
    try:
        lab.solve(saved, 0, 0, 3)
        assert saved.Follower.Placement.isSame(moving.Placement, 1e-5)
    finally:
        A.closeDocument(saved.Name)
        A.setActiveDocument(original.Name)
gui_state()
print('PASS END')
