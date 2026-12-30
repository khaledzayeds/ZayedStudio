# Bounded joint drive · 0.31

[Project](Drive31.FCStd) · [Qt screenshot](Drive31.png) · [Usage](../Desktop.md)

## Verification on Windows with FreeCAD 26.3

The four automated desktop tests passed in sequence in the same Qt session. A 100 s periodic diagnostic appeared during joint_test. Execution continued through all completion markers and the process exited normally.

- drive_test opened the older Axle29 file, rejected 11 mm with a 10 mm maximum, dragged the travel slider using Qt mouse events, applied 45° and 6 mm and reloaded the resulting project. Mode, position and limits survived.
- joint_test exercised the existing temporary preview on the selected pair and all three examples.
- axis_test and mate_test checked prior concentric and planar editing, model changes, STEP solid counts and reopen.

The standalone drive_engine run passed. With a wheel, shaft and attached cap the cap top moved from Z 38 to 43 mm and returned on undo. Redo restored the drive settings. A command beyond 60° was rejected. Moving the cap into a separate stop at Z 46 mm rolled back. After reopening, Revolute and Slider edits succeeded, the old mate editor could not change a locked rotation, and a planar slide moved the cap top to Z 41 mm.

The first combined engine run overlapped the Qt session. Three of four passed. joint_engine exited with code 3221356611 (0xC0020043) and no diagnostic output. Cause unknown.

After the desktop session exited, the unchanged engine suite passed 4/4 using `Tests/run_engines.py axis_engine drive_engine joint_engine mate_engine`. Times including process startup were 21.83, 34.69, 25.95 and 19.75 seconds respectively. This rerun does not establish the cause of the earlier process failure.

## Scope

These are targeted automated checks. The native solver controls a single selected joint in an isolated document. Its pose must match the recomputed Zayed branch before committing. Saved limits are checked by Zayed. No simultaneous loop solving, direct dragging of a solid, continuous collision detection or manual usability assessment was tested.
