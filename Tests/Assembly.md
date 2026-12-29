# Desktop 0.14 · Assembly

- Tests/assembly_engine.py created six panels, including a shelf and a divider. The first test script mistakenly passed document objects to the pair-key function, causing TypeError. Corrected the test to pass internal names and reran the complete sequence. No manual model edits.
- PASS all 15 pairs had less than 0.0001 mm³ intersection in each of four states. Summed volume matched the independent union calculation to within 0.001 mm³. Tested finger joints, tabs, butt and reversed half-lap. Changed 360 × 180 × 260 mm at 6 mm thickness to 460 × 200 × 300 mm at 8 mm, then saved, closed and reopened.
- PASS parsed Panel-Assembly.dxf. Six layer bounds matched nominal panel bounds plus 0.2 mm total kerf compensation. This is a spaced inspection strip, not optimized nesting.
- PASS Tests/assembly_test.py exercised New assembly, Add panel, changing the shelf-to-left joint to tabs, resizing width to 450 and thickness to 8, exploded and assembled views, saving and reopening the four-panel shelf.
- PASS repeated GUI test with the millimetre field. 127 mm gave 50 percent and 55 percent gave 139.7 mm with a 254 mm travel. Opened the saved six-panel assembly in the same application.
- PASS node build.cjs roadmap logic only. No physical cuts, insertion path analysis, press-fit calibration or STEP validation.
