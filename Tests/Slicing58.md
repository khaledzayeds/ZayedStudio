# Slicing Phase 1 · `Core/slicing.py` (branch `feat/slicing`)

Pure-Python parametric wall-slat slicing engine (`Core/slicing.py`) and multi-sheet nesting/export (`Core/flat_layout.py`). Branched from `main` at `482bde1` without modifying any Assembly, FreeCAD UI, or Desktop files.

## What was built

- **`Core/slicing.py`**:
  - `WallSpec`, `WaveLayer` (`replace` / `add`), `HeightFieldLayer` (2D grid hook for photo relief / brush layers), `TVZone` (through-cut or recessed backing), `ShelfSpec`, `BridgeSpec`.
  - Interlocking half-lap back rails (`R-01..`) and vertical slats (`S-01..`) with exact `stock + clearance` slot widths and `slot_ratio` depth.
  - Rails crossing a through-cut `TVZone` remain continuous behind the opening and skip notches for removed slat segments.
  - `IslandIssue` detection (`unmounted_segment`, `detached_by_tv`, `thin_neck`) and `suggest_bridges()` to reconnect TV-split slats.
  - `MinStockIssue` detection with optional `clamp_min_stock`.
  - Minimal pure-Python vector stroke font (`stroke_text`) outputting `ENGRAVE` layer polylines inside each part's bounds.
  - Ordered `AssemblyStep` sequence (rails first, slats `-Y`, shelves `-Y`).
  - JSON recipe serialization (`to_dict`/`from_dict`, `to_json`/`from_json`) ready for `.FCStd` storage in Phase 2.
  - `wave_wall_preset()` (28 slats, 18 mm stock, 25 mm gap, 3 back rails, TV zone, sculpted shelf `SH-01`).
- **`Core/flat_layout.py`** (additive, backwards-compatible):
  - `pack_sheets()`, `sheet_yield()`, pure-Python `write_dxf_layered()` (`AC1015`, `$INSUNITS=4`, `CUT` red layer + `ENGRAVE` blue layer — no `ezdxf` required), and `write_sheets()`.
  - Existing `pack()` and `write()` are untouched.

## Verification (Linux Python 3.12)

Run: `python3 Tests/slicing_core_test.py`

- **9/9 PASS** (`0.065s`, `PASS END`):
  - WaveWall preset counts (`28` slats / `39` split pieces, `3` rails, `1` shelf), CCW closed cut contours, engraved IDs present on every part.
  - Exact slot math (`18.4 × 30.0 mm` at `clearance=0.4 mm`, `slot_ratio=0.5`), verified by exact vertex coordinates and exact polygon areas (`< 0.001 mm²` tolerance).
  - TV zone middle rail skips removed slat notches; `detached_by_tv` islands flagged; `suggest_bridges()` clears TV islands and restores `28` full-height slat pieces.
  - `unmounted_segment` / `thin_neck` / `min_stock_issues` detection and `clamp_min_stock=True`.
  - `HeightFieldLayer` bilinear sampling.
  - All `ENGRAVE` polylines stay strictly inside each part's bounding box.
  - JSON round-trip preserves summary and total area.
  - Multi-sheet packing (`1220 × 2440 mm`, `8 mm` gap): zero overlaps, all vertices inside sheet margins, DXF/SVG exports parse cleanly with closed `CUT` and open `ENGRAVE` polylines.
  - Backwards compatibility for legacy `flat_layout.pack()` and `flat_layout.write()`.

### Preset benchmark (`1220 × 2440 mm`, `8 mm` gap)

- Without bridges: `39` slat pieces + `3` rails + `1` shelf → **2 sheets** (`83.5%`, `27.3%` bbox yield), `22` `detached_by_tv` flagged pieces, `0` min-stock violations, `2.7166 m²` cut area.
- With `suggest_bridges()`: `28` full-height slats + `3` rails + `1` shelf → **3 sheets** (`83.9%`, `44.3%`, `2.2%` bbox yield — bbox packing leaves a small overflow on sheet 3), `0` islands, `2.8910 m²` cut area.

## Phase 2 (requires Windows FreeCAD 26.3 runtime)

- Add `Engine/slice_model.py` to extrude `SlicePart` contours into linked FreeCAD solids (`YZ`/`XY`) and store `WallSpec.to_json()` inside the `.FCStd` document.
- Add `Engine/slice_ui.py` for workspace `3 Slicing` (`Mode`, `Wave`, `TV Zone`, `Shelf`, `Island Check`, `Step` & `Exploded` sliders, `Send to Nesting`) and connect `ROWS[2]` in `Engine/stage_row.py`.
- Run Qt/FreeCAD tests and visual verification on Windows before merging into `main`.
- True-shape nesting (to eliminate the 2.2% sheet-3 overflow on bridged full-height slats) and shelf seat notches are planned follow-ups.
