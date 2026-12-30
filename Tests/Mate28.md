# Desktop 0.28 · planar mate

Windows, FreeCAD 26.3, PySide6 and VTK. Targeted tests in disposable E: copies.

- PASS mate_engine on rerun. Two sequential mates, 90° rotation, a 5 mm local offset, gap, 200 to 300 mm base width, edit and undo, duplicate rejection, document reopen, thickness change, dependent removal and mounting to a side face. Initially opposite normals reversed the U direction. Normalising the direction corrected the rotated offset. The test also used an invalid fixed constraint index. It now looks up the driving Width constraint.
- PASS assembly_engine, body_engine and pattern_engine in the grouped run. That run had 3/4 passing before the mate test index correction. Only mate_engine was repeated after fixing the test.
- PASS mate_test. Programmatically created three bodies and used Qt mouse events and dialog controls to mate and edit them. Changed rotation from 30 to 45 degrees and post length from 75 to 90 mm. Total height followed from 88 to 103 mm. Saved and reopened with three visible parts. The STEP command used an injected file path and reading the export returned three solids. The generated STEP stays local under the project's test output ignore rule.

[Editable fixture](Pedestal28.FCStd) · [Desktop capture](Pedestal28.png)

The fixture demonstrates placement and dependency propagation. It does not establish manufacturability, joint strength, or completion of a Vector-Painter product.
