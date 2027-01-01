# Classic workspace · 0.49

Windows, Qt/VTK, 1366 × 745 maximized client on a 1366 × 768 display. Automated Qt interactions, 2027-01-01.

- PASS classic49_test. Reviewed Features, Sketch, Sheet Metal, Structure System and Direct Editing. Verified placeholder behavior, three tree planes, command search and language switch. The initial malformed Split descriptor stopped startup. Corrected it, clipped labels and a window-width increase on language changes. The final five strips and the Arabic sketch fitted without horizontal scrolling.
- PASS classic_part_test. Clicked Top Plane, drew a 100 × 60 rectangle, extruded 10 mm, picked the top face, drew a 10 mm diameter circle and cut through. Volumes checked against 60,000 and 60,000 − 250π mm³ within 0.01 mm³.
- PASS auto_sketch_test, linked48_test and workspace_test. Covered snapping, multiple contours, rigid link and rotation, tree filtering, dimension edits and undo, view cube and bilingual layout. A diagnostic watchdog logged a stack during the run. All five modules reached PASS END and the process exited successfully.

This covers the desktop workflow, not the full engine suite. Reference pictures and captures stay local. The test fixture uses the owner's optional local icon set.
