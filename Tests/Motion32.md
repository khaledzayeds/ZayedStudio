# 0.32 · Assembly motion

[Sample project](Motion32.FCStd) · [Desktop screenshot](Motion32.png) · [Instructions](../Desktop.md)

## Acceptance

Windows, FreeCAD 26.3 runtime. Automated checks only.

After the UI session exited, the targeted engine runner passed 4/4. Process times including startup were axis_engine 21.08 s, drive_engine 34.07 s, joint_engine 20.24 s and mate_engine 20.65 s.

- **motion_test passed** in the running Qt application. It built a hub, shaft and rectangular cap from editable sketch features. The test projected the cap into viewport coordinates, checked the widget under that point and sent Qt mouse events. The axial drag increased travel and a 60 pixel horizontal Shift-drag set 30°. The dialog then set shaft travel to 4 mm and the child planar gap to 3 mm. The cap reached Z 46 mm. Both relations retained the requested positions after saving and reopening.
- **drive_test passed** in the same session with the older Axle29 file. Slider input, invalid limit rejection, Apply, save and reopen still work. The session exited normally.
- **drive_engine passed** with two native joints in one solver document. The parent moved by 5 mm and 30° and the child moved a further 2 mm. One undo restored both. A separate 16 mm move had a clear end pose but crossed a 1 mm annular stop. Intermediate checking rejected that move and left both source gaps unchanged.

## Limits

One selected joint and one descendant can be driven explicitly together. The remaining descendants keep their relative positions. The editor uses an input surface over the viewport left of the dialog. Dragging a moving descendant operates the primary drive. Use the secondary fields for relative movement. The simulation uses an open branch and does not resolve closed loops.

Apply samples interpolated joint coordinates, up to 1 mm or 3° per interval, limited to 360 intervals. It is not continuous collision detection. The threshold is 1e-6 cubic mm of overlap. Hidden obstacles are excluded. Test coverage does not establish responsiveness on large assemblies or physical clearances.
