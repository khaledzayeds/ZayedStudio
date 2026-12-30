# Desktop 0.27 · Vector Sketch performance and detached pieces

Windows, headless FreeCAD 26.3, standalone PySide6 and VTK, isolated copies on E:. UI checks use Qt mouse events and injected fixture paths. User drawings and derived files stay local.

### Full-detail comparison

Same external SVG, 149.2224 × 150 mm, 60 included contours. Timings cover opening the operation dialog through Apply and viewport refresh. The comparison is between individual runs on the same installation, not a guaranteed speedup. Save and reopen are separate.

| Operation | [0.26](Vector26.md) | 0.27 | Solids | Volume (mm³) |
| --- | ---: | ---: | ---: | ---: |
| Free extrusion 3 mm | 27.03 s | 14.41 s | 12 | 22466.8182 |
| Through cut in 200 × 200 × 6 mm | 39.80 s | 15.17 s | 51 | 195066.3636 |

- PASS vector_engine via Test-Engine.cmd vector_engine. Compared signed mesh volume and triangle area with CAD volume and surface area for both prism directions, including a rotated Front sketch, SVG and DXF holes and islands. Checked cache reuse, largest-only and restore-all edits, blind-cut fallback, rollback, undo and reopen.
- PASS vector_test. Both operations used the fast mesh (11948 and 11652 triangles respectively), matched the original volumes and counts, and reopened. Full detail is still the default.
- The CAD model retains its exact imported polygonal boundaries. The fast display triangulates the cap with constrained edges, then builds side walls. It is used only when the current shape matches the cached CAD shape. Ordinary CAD tessellation is still needed on cold open, for unsupported operations or when planar triangulation is unavailable.

### Largest-only copies

PASS vector_parts_test. Opened both full results, selected Edit operation and checked Keep largest solid only. Each new solid volume matched the largest original solid. Both reopened with one solid and the source profile. The extruded butterfly was 22464.5803 mm³. The cut board was 164697.4398 mm³. The latter retains the outer board and removes all detached interior pieces. No bridges are generated.

For the single-piece variants, planar mesh generation alone took 0.286 s and 0.092 s respectively, compared with 5.388 s and 1.263 s for CAD tessellation on the same shapes. The periodic 100-second stack diagnostics did not terminate either UI run. Both emitted PASS END. These checks were targeted, without a physical cut or a complete suite rerun.
