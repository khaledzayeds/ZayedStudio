# Desktop 0.25 · viewport and tool windows

Windows, bundled FreeCAD 26.3, VTK and PySide6. Ran Qt tests on maximized Studio in an isolated E: copy. Checked the captured windows visually. No CorelDRAW or machine operations. These are targeted UI runs, not a rerun of the entire engine suite.

| Test | Result and scope |
| --- | --- |
| material_test | PASS twice. Three lights, four textures, finite UVs, dark cut walls, different coordinates at 0° and 90°, unchanged Artwork volume, English and Arabic Spline 3D and pricing dialogs. |
| wood_test | PASS. Board creation, material, thickness, grain, through cut, face conversion and reopening. |
| assembly_test | PASS. Four panels, joint switch, edits, explode and reopen. |
| shapes_test | PASS. Curves, circular and linear sketch pattern previews and extrusion. |
| artwork_test | PASS. DXF and SVG previews, Apply, edit, Undo. |
| flex_test | PASS. Playback, sliders, reset, fold and unfold. |
| lab_test | PASS. Hinge samples, settings, DXF and undo. |
| bend_test | PASS. Mouse bend, angle, radius, invalid placement, fold and unfold, edit to 90°. |
| pattern_test | PASS. Move, mirror, linear and circular body patterns, cancel and undo. |
| edge_test | PASS. Mouse fillet and chamfer, validation and edit. |

The final pass repeated material_test and ran bend_test, pattern_test and edge_test after checkbox contrast, folded face projection and edge-preview background adjustments. All cases reached PASS END. Both long runs emitted periodic diagnostic stacks while running. Neither was terminated. The suite does not cover every dialog in both languages.

Run material_test.run(w) with a fresh initialized Studio test window and the Star24.FCStd fixture in a disposable Tests directory. It writes a sample and screenshots there.

[Oak project](Oak25.FCStd) · [Oak](Oak25.png) · [Walnut](Walnut25.png) · [Panels](Panels25.png) · [Bend](Bend25.png) · [Fold study](FoldStudy25.png) · [English](Spline25.png) · [Arabic](SplineAR25.png)

Grain is procedural. Static bent surfaces use dominant-plane mapping, so seams are possible. Fold study uses flat-sheet UVs. Stock colour and laser edge appearance are illustrative.
