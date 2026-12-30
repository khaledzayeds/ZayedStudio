# 0.36 · Smart Joinery validation

FreeCAD 26.3 headless kernel with the Zayed Studio Qt/VTK desktop. All lengths in mm. No machine or stock tests.

## Geometry

- PASS · Tests/run_engines.py body_engine edge_engine flat_engine joint_engine mate_engine smart_engine returned 6/6. This is a targeted regression run.
- Independent baseline · Ran LCInterlocking at ea738145af29b32afe55e029104caa758853b295 against the same 80 × 3 × 35 rib resting on a 100 × 60 × 3 plate, three 10 mm tabs, no gap or kerf. Both implementations gave 8670 and 17730 mm³, a 270 mm³ transfer. This compares volumes on one case only. No external add-on needed to run Smart Joinery.
- PASS · Asymmetric margins, reversed distribution, partial depth, positive clearance, circular corner relief, suppression, thickness and length edits, rollback when the edge became too short or a hole overlapped a tab. Save, reopen, edit count, delete and undo.
- PASS · Annular end onto a flat plate, slanted rib with flush end and widened slot, central screw bore with nut pocket, three separate wedge keys including disable and restore. Flat extraction yielded five parts for the keyed pair.
- Limits · The receiver should be a uniform plate. Through depth uses the farthest opposing plane. Curves require a concentric annular end. The tilted test used parallel planar sides. The solver checks these two bodies, not clearance to other components or insertion paths. Recheck edge and face references after changing topology. A complex preview may block the UI during solids evaluation.

## Desktop

- PASS · Repeated with two constrained sketches and two extrusions. Picked Pad001 Edge4 and Pad Face6. Reopened the 3 mm sample, selected Pad in the tree, changed Length to 4 mm and clicked Apply. The linked second extrusion and its sketch elevation followed. Result volumes were 11680 and 23520 mm³. The saved sample remains at 3 mm.

- PASS · Qt mouse events picked the references in the 3D viewport. Confirmed valid and disabled previews, all three modes, change of fit, edit after Apply, STEP readback as two solids, deletion from result, undo and Arabic command label. The test uses programmatically created stock. No claim of a human test.
- PASS · edge_test exercised Fillet and Chamfer. flat_ui_test exercised dimension linking, linked copies, Fit slot and two laser layouts including the lantern.
- Initial failures · FreeCAD startup cleared a test import of Path. Moved that import after the kernel. A rapidly reopened tool encountered an already deleted shortcut. Split editors now disable their own escape binding on close and restore only live shortcuts. The original UI log reported PASS despite a Qt callback traceback. Clean reruns were required. The diagnostic harness periodically dumps stacks at 100 seconds during longer runs.
- Files · [Preview](Smart36.png) shows the loose preset. [Project](Smart36.FCStd) and the locally generated STEP (excluded by repository rules) use nominal fit. [DXF](Smart36.dxf) has **0.16 mm full kerf already applied**. Do not compensate twice. Outer plate path measures 100.16 × 60.16, the three inner paths 9.84 × 2.84. Kerf and press fit must be calibrated on the actual material.
