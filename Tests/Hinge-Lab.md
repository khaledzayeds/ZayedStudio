# Desktop 0.13 · Hinge lab

- PASS Tests/coupon_engine.py on Wood Bend 2 in Living-Hinges.FCStd. Parsed both 1:1 DXF files independently. Hinge-Samples.dxf has 112 open slot paths, Pitch-Samples.dxf has 84. Each layout includes 6 closed outlines and 21 closed identification holes. Checked physical ID counts, measured pitch, outline and hole kerf compensation, grip clearance, subset IDs and 225.586723 × 146.4 mm path bounds.
- PASS Studio.pyw --test via Tests/lab_test.py. Opened the comparison dialog. Exported all six patterns, then five patterns excluding number 03, then six pitch variants. Both full exports matched the measured files byte for byte. Invalid choices disabled export and Use. Applied sample four to the second bend only and verified undo restored all three configurations. No manual edits.
- PASS node build.cjs roadmap logic. No physical cuts or machine validation. See Desktop.md for configuration and numbering.
