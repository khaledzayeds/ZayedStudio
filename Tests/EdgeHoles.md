# Desktop 0.21 · Hole offsets

Automated Windows checks using the FreeCAD 26.3 Python runtime. Human acceptance pending.

- edge_holes_engine.py passed. The source rectangle starts at (10, −10). Four Ø8 holes have offsets of 25 and 20 mm. Binding followed by Undo restored all eight center coordinates. Redo restored edge constraints. At 300 × 150 × 10 the volume was 447989.38 mm³. After saving [EdgeHoles.FCStd](EdgeHoles.FCStd), closing, reopening and changing width to 250 mm the volume was 372989.38 mm³. Editing one right offset to 30 moved its center to X = 230.
- Outside circle rejected without partial edits. Binding one circle left the other independent. After widening the rectangle the remaining circle could be bound in a second operation.
- The initial individual-button test failed on visibility during inspector refresh. The corrected test waits for layout and selects the sole visible LinkHole control, avoiding hidden controls pending deletion. The final run passed individual binding followed by binding the remaining three circles and verified zero degrees of freedom.
- edge_holes_test.py uses QtTest events for a 200 × 100 rectangle, four Ø8 circles and the Modify menu. Application API calls for extrusion and resize verified the right center moved from 175 to 275 mm at width 300 and final volume was 297989.38 mm³. [View the sketch](EdgeHoles.png).
- auto_sketch_test, sketch20_test and sketch20_tools_test passed during this iteration before final label spacing adjustments. No manufacturing or physical tests.

The saved fixture and the screenshot show different stages. Use local sketch coordinates for offsets. The command targets a single axis-aligned rectangle drawn with Rectangle and circles with editable center dimensions. It does not check all possible collisions after later resizing.
