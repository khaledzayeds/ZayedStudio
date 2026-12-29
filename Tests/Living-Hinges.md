# Desktop 0.11 · Living Hinges

- PASS Tests/hinge_engine.py. Generated six styles on an inclined strip. Applied Straight, Serpentine and Hex to the three bends of the 360 × 125 mm sample, rejected invalid settings and export before unfolding. Verified persistence across save, close, reopen, selective removal and a fold cycle.
- Read Living-Hinges.dxf as group codes. HINGE_01, HINGE_02 and HINGE_03 contain 18, 28 and 37 open LWPOLYLINEs. Measured pitch in local coordinates was 3, 2.5 and 4 mm respectively. The first bridge spans 2.2 mm between endpoints with a 0.2 mm kerf. All 83 paths match generated vertices within 1e-8 mm. Two closed CUT contours follow. No manual geometry changes.
- PASS Studio.pyw --test with Tests/hinge_test.py. Tree node selections, live strip redraw, disabled Apply on invalid spacing, independent changes and Cancel. Unfolded using the ribbon. DXF button output matched the measured file byte for byte with a temporary output path. Reopened the project.
- PASS node build.cjs roadmap logic. Test coupons and physical production remain unverified.
