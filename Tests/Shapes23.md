# Desktop 0.23 · Sketch curves and patterns

Windows, FreeCAD 26.3, standalone Qt/VTK. All checks here are automated. No physical fabrication or human sign-off.

- Test-Engine.cmd passed 20/20 engine scripts. shapes_engine covers open editing operations on closed spline and Bézier profiles, linked linear copies, pole movement, undo, dissolve, extrusion, a circular pattern of holes with measured volume, save/reopen, source diameter edit, count edit, undo, rejection of a duplicate pattern and a negative partial sweep of a line plus arc.
- Eight QtTest modules passed across runs. shapes_test exercised mouse input, control point drag on each curve, cancel and apply on circular preview, undo, linear step (25,10), closed spline and 10 mm extrusion. rosette_test opened the supplied sample, edited the eight-petal pattern to seven from a linked copy, verified the solid volume changed, dissolved and undid it. Regression checks were sketch20_test, auto_sketch_test, edge_holes_test, chain_test, label_delete_test and sketch20_tools_test.
- rosette_sample.py generated [Rosette23.FCStd](Rosette23.FCStd). The 160 × 160 × 5 mm plate combines a closed interpolating spline, eight Bézier petals and five circular holes. After reopen a control point edit moved the opposite petal and a diameter change from 6 to 8 mm removed an additional 175π mm³ across all five holes. The saved file is the original version.
- Initial issues corrected during validation included a test import reset on CAD initialization, an incorrect sample geometry index, a snapped click creating an unintended Ø1 circle, and stale dimension coordinates after ribbon resizing. The original label drag test passed after refreshing display coordinates on resize.

[Control polygons](Curves23.png) · [Circular pattern](Circular23.png) · [Extruded example](Rosette23.png)

Geometry is stored as native sketch elements. Studio manages links using persisted sketch geometry IDs and StudioPatterns. Edit through Studio to propagate changes. Linked copies are not independent solver constraints, so the native degrees of freedom can include copies. Dissolve before deleting individual members. One linear direction per group, at most 128 positions and 512 total elements per group. No nested arrays or automatic collision-free spacing.
