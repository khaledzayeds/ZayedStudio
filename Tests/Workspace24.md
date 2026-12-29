# Desktop workspace · 0.24

Windows, bundled FreeCAD 26.3, PySide6, VTK, maximized 1366 × 745. Tests ran in a separate copy on E: with an isolated profile. These are automated Qt mouse events and visual inspection of the captured windows. No manual CorelDRAW or laser test.

| Check | Result |
| --- | --- |
| workspace_test | PASS. Loaded Star24.FCStd, clicked the cube's top face and checked the camera direction. Filtered and restored the feature tree. Clicked all eight tabs. Changed the sketch from 180 × 110 to 210 × 130, checked the extrusion volume, undid both changes in one step and verified the original volume. Switched to Arabic, checked RTL and hid/restored the panels. |
| shapes_test | PASS. Spline and Bézier handles, circular and linear patterns, undo and closed spline extrusion. |
| auto_sketch_test | PASS. One sketch, rectangle, circles, exact and fractional positioning, Finish. |
| sketch20_test | PASS. Decimal and angular inputs, selection, deletion and Undo. |
| label_delete_test | PASS. Dimension position after batch deletion, undo/redo and reopen. |
| artwork_test | PASS. Face selection, DXF and SVG preview and Apply, artwork position edit and Undo. File paths injected into the picker. |
| P2/test_model.py | PASS. Dimensions, cut validation including a missed cut, rollback, save and reopen. |

First layout review found horizontal overflow. Removing spin arrows then left only one pixel for numeric text in Qt Fusion. Restored spin buttons, added field-width and scroll checks and repeated workspace and artwork tests in English. The other four UI checks ran with Arabic startup in the test harness before the final spin-box adjustment. The full engine run belongs to [the artwork stage](Artwork24.md).

[Model](Workspace24.png) · [Sketch](WorkspaceSketch24.png) · [Arabic fabrication](WorkspaceArabic24.png)

To repeat, use an isolated copy of Tests and load each UI module's run(w) in a maximized, initialized zayed_desktop.Studio(True) window with the Qt event loop running. Use a fresh document between cases. Check for PASS END and no tracebacks, as UI tests log exceptions. artwork_test regenerates its fixtures in that copy.
