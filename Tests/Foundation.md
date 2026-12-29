# Desktop 0.18 • Design foundations

Reference 2f47b19. Windows, bundled CAD 26.3, standalone Qt/VTK, 1366 × 745. Tests and temporary documents on E. No changes to FreeCAD sources.

## Acceptance • PASS

Tests/foundation_test.py uses QtTest mouse and keyboard events in the live desktop app. It clicks the plane picker, draws by dragging, types exact values in the inspector and clicks Apply. Geometry is read back from the document. File selection is automated by supplying a test path to Save and the desktop loader. New closes the saved document before reload. These screenshots are from the automated UI run, not a separate human trial.

| Step | Observed | Result |
| --- | --- | --- |
| Top XY, one 200 × 100 rectangle and four Ø8 circles | 8 sketch elements | PASS |
| Extrude 10 | 197989.380702 mm³ | PASS |
| Double-click the sketch, select a circle, Delete | 7 elements, 21 constraints, 198492.035526 mm³ | PASS |
| Set width to 300 | 298492.035526 mm³ | PASS |
| Select side face, 100 × 8 rectangle, extrude 40 | 330492.035526 mm³ | PASS |
| Set width to 250 | 280492.035526 mm³, same support object, 40 mm projection | PASS |
| Delete shelf and undo once | 248492.035526 then 280492.035526 mm³ | PASS |
| Save, close and reopen | 280492.035526 mm³, same body group order, labels, constraint signatures, values and extrusion depths | PASS |

Volume tolerance 0.01 mm³. Fixture [Foundation.FCStd](Foundation.FCStd). [Sketch](Foundation-Sketch.png) · [First extrusion](Foundation-Pad.png) · [Shelf after reopen](Foundation-Shelf.png).

## Other checks

- foundation_menu_test.py passed the Qt context menu event, verification of both dependent labels, cancellation, tree Delete with explicit focus, one Ctrl+Z, badge deletion, construction, segment deletion and visible open ends. The first test attempted Delete without restoring tree focus after a menu cancellation. The final test reselects the item before pressing Delete and checks the response buttons.
- Re-run with the bundled Python environment and the project's Engine, P2 and Tests directories on PYTHONPATH. The desktop entry is Studio.pyw --test. For the extra menu check use foundation_menu_test.run(w) on a separate test window with the saved Foundation.FCStd fixture. For repeatable UI tests retain the original screen resolution and avoid interacting with the test windows.
- Temporary test setup initially exhausted space on the system drive. All subsequent test runs use a workspace on E. The launcher now sets process-local TEMP, TMP and TMPDIR beneath P1/profile, leaving system settings alone.

- foundation_engine.py passed the geometry sequence, deletion of the parent feature and a single undo restoring its dependents.
- relations_engine.py passed XZ and YZ normals, Horizontal, Vertical, Coincident, Equal, Concentric via coincident centers, constraint deletion, construction mode, geometry deletion with undo for lines, arcs and circles, and diagnostics for open ends and crossing circles.
- All 14 pre-existing Tests/*_engine.py scripts passed on completed runs. Tests/suite.py, Tests/forms_test.py, Tests/sheet_test.py and P2/test_model.py passed. Work ran in a separate fixture directory so outputs would not replace tracked examples.
- multi_engine.py initially returned “Bend no longer fits” while editing the first bend. Both the unmodified reference and a rerun with this stage passed. The cause was not isolated. No wood bend changes.
- Initial failures included premature Qt events, an off-viewport popup coordinate in RTL, center handles obscuring small circles, and dimensions outside a narrow viewport. Adjusted event timing and visible list hit-testing, scaled center picking by projected radius, and refit after a dimension edit moves handles out of view. The chain and tools tests schedule the input response after moving the mouse. No geometric tolerances were relaxed.
- Scope covers ordinary single-solid parts. An operation that would invalidate an existing downstream solid is rolled back. A fully driven circle needs its center dimensions released before constraining its center to another circle. Assembly mates, drawings and new fabrication operations remain outside this stage.

## Desktop regressions • PASS

Completed 15 existing standalone Qt workflows in separate test sessions with project fixtures on E. Each reached PASS END. pattern_test, part_test, handles_test, chain_test, face_test, tools_test, edge_test, desktop_test, wood_test, bend_test, multi_test, hinge_test, flex_test, lab_test and assembly_test. Repeated handles_test at 893 × 520 as well as the maximized layout. The initial chain and tools runs stalled waiting for a dimension dialog. The test timers were moved after mouse movement and both passed on rerun.

plane_test.py passed mouse selection of Front and Right, drawing a line, applying Horizontal on Front and Vertical on Right through the relations menu and adding a circle to each existing sketch. The other three new relations were verified at the engine level.

The standalone sheet_test checks also passed, including DXF measurements, box export and pricing. The legacy FreeCAD GUI workbench layout test is separate from the standalone desktop app and was not run.
