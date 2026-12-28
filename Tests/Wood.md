# Desktop 0.8 — Wood Base

- PASS wood_engine.py with bundled headless FreeCAD. Reordered pathlib import after FreeCAD initialization following a Path NameError. No manual geometry or DXF edits.
- PASS closed sketch, native through pocket, resize 200 to 350 mm and thickness 3 to 4 mm, change kerf without volume change, save, close and reopen Wood-Board.FCStd.
- DXF polyline measurements in mm, nominal 120 height and Ø22 at (60,40). Before with 0.20 kerf measured 200.200 × 120.200, Ø21.7972 at (60.0014,40.0012). After with 0.30 kerf measured 350.300 × 120.300, Ø21.6987 at (60.0006,40.0013).
- PASS zero thickness rejected, blind pocket rejected for laser, XZ extrusion converted in place.
- PASS Studio.pyw --test with wood_test.py. Qt button clicks and tree selection, scripted sketch geometry and face selection, material and thickness changes, through cut volume, save and reopen, conversion of a 6 mm pad. Arabic screenshot Wood-Preview.png.
- PASS node build.cjs checks roadmap navigation only. No physical cut, manual mouse acceptance or production calibration.
