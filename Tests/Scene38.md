# Desktop 0.38 · Direct selection and placement

Run on Windows with the Zayed Studio desktop, PySide6, VTK and the FreeCAD 26.3 kernel. Qt mouse events exercise the application in a disposable workspace. No user documents or physical machinery were used.

## Examples

- [Two-curve surface project](Surface38.FCStd) · [control point](Curve38.png) · [surface preview](Surface38.png)
- [Face mate with local axes](Mate38.png) · [11-panel placement](Panels38.png) · [existing lantern example](FromDrawing35.FCStd)

## Desktop checks

Fourteen distinct automated desktop checks passed across the implementation runs. The final desktop batch repeated scene_test with hover checks, ran model_scene_test and confirmed smart_test and bend_test still pass. The latter two covered skipped joint instances, linked resize, bend preview, invalid placement, fold and unfold.

Final engine batch · 4/4 passed with Tests/run_engines.py assembly_engine drive_engine pattern_engine sections_engine. The assembly fixture exercised six panels, pairwise intersections, changes in joint type and stock dimensions, reopen and six DXF layers with kerf. These are targeted tests, not a complete suite run.

- PASS · scene_test picked two faces, checked preselection under the cursor and dragged the gap axis. It created a planar face, a ruled surface from two model edges, drew a spline and Bezier by mouse, dragged a control point along Z and selected the two curves for a surface loft.
- PASS · model_scene_test built a solid loft between circles of radius 10 mm. Cancel preserved the original 50 mm separation and camera position. Moving the upper sketch to 70 mm increased volume from 5000π to 7000π mm³. Profile/path picks built a surface sweep and a solid sweep. A half revolution about Y measured 4000π² mm³.
- PASS · mate_test and axis_test checked linked planar and axial parts, edits, reverse orientation, resizing, STEP and reopen. drive_test exercised limits, slider input, committed rotation and travel and reopened the joint. joint_test exercised the selected mate, wheel, hinge and drawer in isolated preview sessions. Direct dragging of the moving branch was not separately verified in this pass.
- PASS · assembly_test created four panels and changed a joint to tabs. context_test converted a face and inserted an offset STEP solid. pattern_test exercised Move, Mirror, two-row Linear and Circular with cancel and apply. flat_ui_test covered linked dimensions, a linked copy, Fit slot and two sheet layouts.
- PASS · build_from_drawing_test used the existing Hilal DXF and operator-specified positions. It checked the eleven preview meshes, created eleven vector sketches and eleven extrusions, reopened them, validated dimensions and pairwise interference below 0.0001 mm³ and counted 199 DXF contours. Placement is manual. The screenshot shows preview colours.
- PASS · vector_parts_test checked the largest-solid option on the existing vector extrusion and cut samples, then verified volumes on reopen.

## Scope and debugging

The first sections_engine attempt failed with "argument 1 must be str, not tuple". LinkSubList groups subelement names. The reader now expands them in order. The rerun checked a same-body edge pair and a face/whole-sketch loft through save, reopen and resize. The harness prints periodic diagnostic stacks at 100 seconds, so the PASS END marker and absence of callback exceptions were checked separately.

The surface picker accepts a complete single-contour sketch or curve, one edge or the outer boundary of a face per section. A face with holes supplies its outer wire only. Recheck references after changes that renumber edges. Move section previews directly linked forms on free sketches only. Heavy boolean operations still run on the UI thread. Drawing placement uses a temporary mesh until Apply. Imports do not infer mates. The full 2D path editor, file pickers, sheet layout and export keep their dedicated interfaces.
