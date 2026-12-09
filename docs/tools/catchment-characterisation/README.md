# Outlet catchment characterisation — Issue #7 review candidate

**Not production-approved.** Local-only workflow for reporting point outlets and an ordered DEM stack. It calls existing Ryan Tools for DEM composition, GRASS single-flow-direction routing, full point catchments, and longest flow paths. It writes GIS and calculation evidence, never requests data from ARR/RFFE, never modifies the supplied project, and never automatically certifies a D8 path as a regional-method mainstream.

See [issue work record and validation](../../work/issue-7-catchment-characterisation.md) and [fixture oracles](../../../tests/fixtures/catchment-characterisation/README.md). Consumer is [regional flow PR #5](https://github.com/phantom-branch/improvement-opportunities/pull/5); no changes to that PR. Review candidate targets the verified Ryan Tools main `575409ad2a3f0be69ebdd052b54b8fd4aeec2480`. Upstream PRs #382, #376 and #384 remain unmerged; do not install their drafts or alter the pin without requalification.

## 1. Prepare project inputs

Keep all actual survey, DEMs, locations, config, and results in a **local authorised** project data folder, never in this public repository. Use original survey files read-only. In local QGIS MCP, first inventory loaded layers and their physical data sources, extents, CRS, native resolution, vertical metadata, NoData masks and rights. Identify the reporting point geometry (e.g. culvert **upstream** inlet representing the desired drainage area, not road centre or downstream outlet). Export one point per stable reporting ID to a CSV with coordinates from geometry, not stale attribute values:

```csv
catchment_id,x,y
SYNTH_A,500045,7600035
```

Coordinates are x=easting/lon and y=northing/lat in the declared `outlet_crs`. ID must be 1–80 safe ASCII alphanumerics, underscore, period, hyphen, start alphanumeric, not end in a period, unique case-insensitively, not a Windows device name.

The config is a JSON file; paths relative to the JSON folder or absolute local paths are accepted. Set optional boolean `synthetic_data: true` for every synthetic terrain/outlet experiment, including genuine GRASS routing on invented terrain. It defaults to false for actual data; fixture-routing always marks data synthetic regardless of this setting. Example (invented filenames/coordinates, replace all provenance placeholders in an authorised project):

```json
{
  "analysis_crs": "EPSG:7851",
  "outlet_crs": "EPSG:7851",
  "vertical_datum": "AHD71",
  "analysis_resolution_m": 10,
  "analysis_grid_evidence": "Grid/datum/scale rationale and terrain extent review reference",
  "max_analysis_cells": 100000000,
  "snap_tolerance_m": 15,
  "snap_policy_evidence": "Approved project-specific snap limit and review reference",
  "fill_depressions": false,
  "conditioning_evidence": "Reviewed treatment, known culvert/levee/sink assumptions",
  "outlet_source": "Approved reporting outlet layer/revision and geometry export reference",
  "grass_executable": "grass",
  "outlets_csv": "outlets.csv",
  "dems": [
    {"path": "fine.tif", "crs": "EPSG:7851", "vertical_datum": "AHD71",
     "z_units": "m", "nodata": -9999, "source": "Survey/source revision, rights, vertical provenance"},
    {"path": "regional.tif", "crs": "EPSG:7851", "vertical_datum": "AHD71",
     "z_units": "m", "nodata": -9999, "source": "Regional DEM version, rights, vertical provenance"}
  ]
}
```

Values 10 m, 15 m, 100 million cells and AHD71 above are examples **not recommendations or defaults**. Choose analysis extent, projection, cell size and memory budget appropriate to the entire upstream basin (not hydraulic model extent or SGS resolution). Use a wide enough DEM to encompass all divides plus buffer, with no unreviewed clipping, and consider a separate mosaic for widely separated sites. Set expected NoData from metadata (JSON null if not declared; use valid raster mask). Require single-band north-up GeoTIFF, metre elevations, one common documented vertical datum and matching **2D projected metre CRS** for all DEMs in the current pin. Missing or inconsistent CRS, units, scale/offset, datum, unknown datum, compound/3D or rotated source is rejected; evidence still needs human verification. The tool cannot prove a declared vertical datum. Mixed horizontal CRSs are deliberately held pending #384; prepare any needed horizontal reprojection separately with explicit grid, resampling, pipeline, vertical-shift suppression and pre/post elevations, reviewed by the owner. Never simply assign a different CRS or assume ellipsoid heights are AHD.

List DEMs high-to-low priority (best appropriate quality first), not by name. Ryan's mosaic uses bilinear reprojection/resampling to a square grid aligned to resolution multiples; highest-priority finite valid pixel wins, coarse fills NoData. It does not increase physical information in coarse areas. Record source dates, vertical datum conversion if any, nominal accuracy, DEM/DSM vs bare earth, acquisition, masks, priority reason, and licences. Inspect overlap differences and seam jumps; a valid source-index pixel is not proof of realistic channel connectivity.

A positive snap radius chooses the largest absolute accumulation candidate, then shortest distance and stable row/column tie; this is Ryan's existing policy. A zero radius selects the containing cell, but this bridge accepts it only if original point is at centre within numerical tolerance; use an explicitly approved nonzero radius for actual shifts. The algorithm does not relocate an outlet outside its declared tolerance, nor assume a move across a divide or road is justified. Review original versus snapped point, elevation, road/culvert alignment, streams and candidate neighbours. No automatic terrain burning; do not silently fill sinks. If fill is enabled under approved policy, Ryan calls GRASS r.fill.dir before routing and preserves both DEMs; the bridge samples the **unconditioned analysis DEM** along the routed path for EAS.

### Optional engineering review diagnostics

These options are independent and opt-in. Omit both for the original workflow. They **never** constrain terrain/directions or choose a different primary outlet, and never approve a catchment. Example additions to the config (invented settings, **not default or recommended engineering tolerances**):

```json
{
  "reference_comparison": {
    "path": "reference_snapshot.gpkg",
    "layer": "full_reference",
    "id_field": "catchment_id",
    "source": "Reviewed local reference version, full-area membership and outlet association evidence",
    "max_abs_area_difference_pct": 10,
    "min_iou": 0.9
  },
  "snap_sensitivity": {
    "radii_m": [0, 10, 20],
    "evidence": "Project-specific diagnostic radii and reason for testing alternative cells",
    "max_abs_area_difference_pct": 10,
    "min_iou": 0.9
  }
}
```

- **Reference comparison:** export a closed local GeoPackage snapshot (not a live editing database with a SQLite journal/WAL) with one valid nonempty 2D Polygon/MultiPolygon per exact text `catchment_id`, in the **same horizontal projected metre CRS** as the analysis grid. When starting with incremental RORB/model subareas, independently verify the active model, downstream connectivity and contributing membership, dissolve the correct complete upstream grouping per reporting outlet, document revision and any necessary reviewed reprojection separately. Do not use reference polygons to clip the DEM, burn streams, select a snap or infer full-area truth. Unmatched outlet IDs are explicitly `NO_REFERENCE`; unknown reference IDs, duplicate features, invalid geometry, missing CRS/nonmatching CRS and invalid settings fail before routing. No automatic geometry repair or union of ambiguous subareas.
- **Reference metrics:** planar projected m², not ellipsoidal or a stored area attribute. With reference area R, derived area D and intersection I, union U=R+D−I; extra=D−I; missed=R−I; symmetric difference=R+D−2I; signed area difference % = 100(D−R)/R; intersection over union (IoU)=I/U. This distinguishes matching areas from matching locations. Both original and snapped distances to reference are retained (zero inside/on the polygon; not distance to boundary). A tiny numerical overshoot of intersection above the smaller area is accepted only within 1e-12 relative / 1e-8 m² absolute and rounded to that smaller area; other inconsistent areas are rejected. A comparison is flagged if absolute percent difference exceeds the explicitly supplied limit, IoU is below its limit, or either point lies outside the reference. Equality at a limit is permitted. The reference itself may be wrong.
- **Snap sensitivity:** supply 1–8 distinct finite nonnegative radii (at least one different from the primary), with the primary `snap_tolerance_m` automatically included; no default diagnostic radii or limits. Each trial reuses the same original point, immutable analysis grid, raw elevation, validity mask and signed accumulation plus Ryan's existing strict `delineate_outlet_catchments` API. The primary radius reuses its validated area if available. Otherwise it is attempted separately as an **area-only diagnostic**. Check complete status, actual shift within the trial radius, area/count consistency and positive exact accumulation; blocked trials have blank area and reason. Each successful trial shows the actual row/column, centre, shift, full area, cell count, signed area change and IoU relative to the **original fixed primary** geometry (not the best-matching reference). If the primary geometry was unavailable, leave comparison metrics blank. List different selected cells; retain failed trials rather than inventing zero areas. This is a sensitivity test of the existing maximum-accumulation policy at specified radii, **not exhaustive enumeration of possible channel cells at each radius**, not a search for the best reference fit, and not a guarantee of intended inlet/tributary connectivity. No changes to the primary radius, original input, main geometry, path/EAS, eligibility or selected point. Trial areas are not trial EAS/flow estimates. Radii larger than the approved primary are diagnostic alternatives only; actual candidates require review before any new primary run. Each extra radius repeats point extraction on the full saved grid; keep the trial set small on large grids.

All diagnostic rows carry physical acceptance `UNVERIFIED`. If differences exceed limits, `DISCREPANCY_REVIEW` and the corresponding `REFERENCE_AREA_OR_OVERLAP_REVIEW`, `OUTLET_OUTSIDE_REFERENCE_REVIEW`, `SNAP_AREA_OR_OVERLAP_REVIEW` warnings are added. Missing/unavailable/failed comparisons, blocked trials and distinct cells have explicit statuses and warnings. `WITHIN_DECLARED_LIMITS` only means the chosen numerical limits were not exceeded; it is **not** an approval. A primary `BLOCKED` row stays blocked even if a trial has a complete area. Primary `REVIEW_REQUIRED` remains unapproved; any flagged physical discrepancy must be reconciled in the reviewer evidence, not silently overridden or tuned to the reference. New thresholds require owner-defined engineering rationale, not inherited fixture values.

## 2. Execute local workflow

Use the approved separate Python environment with Git, pinned Ryan Tools checkout, GDAL/Rasterio, Fiona, NumPy (supports trapezoid), Shapely, pyproj and installed GRASS executable. This bridge is an optional local script, not a new native dependency in the portable package. Use Ryan Tools documented environment (check its licence and version), not a blind upgrade of the office environment. In Windows PowerShell from improvement-opportunities checkout:

```powershell
python -m pip install --no-deps -e .
$env:PYTHONPATH = "C:\approved\ryan-tools;$(Resolve-Path ./src)"
grass --version
python docs/tools/catchment-characterisation/native_run.py --ryan-checkout C:\approved\ryan-tools --config C:\local\project\config.json --output C:\local\project\catchment_run_01
```

Use an approved explicit executable path in JSON (including `.bat` if supported by the installed GRASS distribution); verify GRASS commands in that environment. Bash equivalent: `export PYTHONPATH="/approved/ryan-tools:$PWD/src"`. Script verifies Ryan git HEAD and clean tracked files and import location. Run output folder must not exist; a failed run remains diagnostic only; use a new folder to retry. No manifest means no export. Row-level errors are marked BLOCKED, not fabricated zeros. A successful process exit is **not** engineering acceptance.

## 3. Methodology

- **Terrain and direction:** maintained `compose_terrain` then `process_terrain` invokes GRASS 2D single-flow-direction `r.watershed -s` using unweighted accumulation; the output grid is validated against the mosaic. [GRASS 8.5 r.watershed manual](https://grass.osgeo.org/grass-stable/manuals/r.watershed.html) describes direction/accumulation, including negative counts for likely underestimation. Check actual installed version; no absolute-value substitution for count validation.
- **Full area:** `delineate_outlet_catchments` with `allow_partial=False`, no clip, one snapped point. Cells draining to that point are counted **including outlet cell**, polygon union preserved (multipolygons allowed for diagonals); area must match cell count × cell area, positive GRASS accumulation and polygon planar area. Reject edge-touch, unknown/NoData neighbour, cycles, invalid polygon and partial outputs. Conservative edge/NoData gate may reject a real basin: enlarge terrain or resolve coverage with engineering evidence, do not override in this bridge.
- **Full D8 path without a second routing engine:** point API lacks full path; call maintained `delineate_inflows` with tiny interior square within the snapped cell. All-touched rasterisation should select exactly that cell. Each entry is an exterior partition with route terminating at the seed. Its own local area is not the full catchment. Require entry union + outlet pixel equals point polygon, sum of individual entry areas + outlet cell equals full raster area, cumulative areas agree, and all entry outlets equal snapped cell. Select maximum connected path length (stable inlet tie), reverse Ryan's headwater-first path for raw sampling. No threshold-stream truncation, largest-accumulation-branch heuristic, reach slope substitute or half-pixel length extension. It is a D8 centre-to-centre horizontal inferred path; engineer must verify natural mainstream to divide, against source resolution, actual drainage lines, culverts, dams, depressions and catchment method definition. Retain any ties/alternatives via entry lengths; inspect the chosen path. The analogue may not be the mapped mainstream; if not, hold, correct in a separately reviewed workflow, do not label it as approved.
- **Coordinates:** planar polygon centroid (not outlet, not point-on-surface); centroid can lie outside concave catchment. Original and snapped point, row/col and distance recorded. Use pyproj explicit XY transform to EPSG:4326, disallow ballpark, longitude east positive / latitude south negative. Check relevant datum transformation against QGIS. Projected planar m² and m converted respectively by 1e6 and 1000; local projection scale should be justified, not unqualified geographic area.
- **EAS** as defined in [Tony Ladson, 2017, equal-area slope derivation](https://tonyladson.wordpress.com/2017/03/04/on-the-calculation-of-equal-area-slope/) (referencing McDermott & Pilgrim and NZ 1980), and the existing Ryan `functions/hydrology/profiles.py::equal_area_slope`: traverse from outlet x=0 to headwater x=L, x and z in metres; hold outlet elevation z0, integrate piecewise-linear z-z0 by trapezoids at every centre, then S=2 ∫(z-z0)dx/L² (m/m). Report S×1000 m/km, S×100 percent. The independent portable oracle uses actual uneven spacing; reverse only with explicitly declared headwater-first chainages. Does not shift to minimum elevation, abs(), clip or substitute uniform endpoint slope. Zero/negative S blocks handoff; local adverse segments/depressions flagged even if overall S positive. Compare raw vs conditioned elevations and examine raw profile; consider sensitivity to resolution/sampling. Minimum elevation is not necessarily the outlet. Legacy Ryan EAS.py takes km and m, yields m/km in its core return despite a misleading inline m/m comment, subtracts profile minimum, and has inconsistent /1000 verification. Use maintained outlet-datum routine, not legacy plotting script. See fixture reference calculations.
- **Nested/overlap:** each outlet is processed independently and retains its full upstream polygon. Pairwise containment recorded as upstream/downstream relations; no subtraction for regional methods and never sum nested areas. Duplicate snapped cells or intersecting non-contained polygons block affected IDs. Incremental area for other purposes is a separate downstream full polygon minus union of selected contained upstream polygons; do not feed incremental data into PR #5. This tool does not infer hydraulic inflow boundaries or apply exclusions.

## 4. Outputs and reviewed handoff

| File | Meaning |
|---|---|
| terrain/analysis_dem.tif, terrain/terrain_source_index.tif | Raw priority DEM, 1-based source rank (0 means uncovered) |
| directions.tif, accumulation.tif, conditioned.tif | Persisted same-grid GRASS outputs (or explicitly synthetic precomputed directions in fixture mode) |
| catchments.gpkg | full_catchments, mainstream_paths (outlet first), original_outlets, snapped_outlets, centroids; join by catchment_id |
| profile-ID.csv | Original analysis DEM elevation m at every D8 path vertex, distance from outlet m |
| characteristics.csv | area m², length m, signed EAS m/m, transformed coordinates, QA status and warnings |
| manifest.json | Effective config, input/associated-file SHA256, exact Ryan revision + bridge hash, versions, CRS WKT/transformation pipeline, grid, source rank counts/seam jump, raw/conditioned max difference, integral, snap, branch lengths, nesting, derived output hashes |
| reference_comparison.csv (optional) | One reference QA row per original outlet: areas, overlap, original/snapped point distances, explicit comparison status/reason, unverified physical acceptance |
| snap_sensitivity.csv (optional) | One area-only trial per original outlet and radius, including fixed primary; actual cell/shift, full area, baseline-relative difference and IoU, blocked/unavailable reason |
| qa_review.gpkg (optional) | Copies of supplied reference polygons and successful trial basins/outlets as separate layers; join trial layers using catchment_id and radius_m; no trial replaces the main GPKG |
| qa_diagnostics.json (optional) | Effective diagnostic settings, input reference SHA-256/CRS/layer/source, arithmetic module hash, explicit physical acceptance UNVERIFIED; included with CSV/GPKG hashes in manifest |
| review_template.csv | Empty reviewer/evidence fields and run manifest hash for eligible primary records only |

A reviewer must reconcile optional reference/snap diagnostics when supplied, and inspect source metadata, edge/NoData, resolution sensitivity, DEM source index and overlaps, original/snapped outlet, full area and nesting, channel connectivity, signed/conditioned profile, coordinate transformation, and native acceptance. A row marked REVIEW_REQUIRED merely means it passed automated gates. Copy the template to a separate reviewed CSV, **remove every unreviewed row**, fill reviewer and review_evidence (specific local engineering review document/reference with conclusions), region and region_evidence. Only Flavell-compatible typical Pilbara area with documented evidence should use `pilbara_typical`. Otherwise `other` or blank; rainfall must be supplied via separately reviewed workflow, never fabricated. Do not change the manifest, profiles or characteristics; if a fix is necessary re-run and re-review.

```powershell
python -m improvement_opportunities.catchment_characterisation --run C:\local\project\catchment_run_01 --review C:\local\project\reviewed.csv --output C:\local\project\catchments_reviewed.csv
```

Exact 18-column PR #5 header; area_m2/1e6→area_km2, length_m/1000→mainstream_length_km, eas_m_per_m×1000→eas_m_per_km, EPSG:4326 fields, `equal_area_mainstream` only after explicit reviewer attestation, geometry/slope locators contain run hash and reviewer evidence. Rainfall fields blank. Exporter verifies artefact hashes, profile metrics/units and reviewed IDs, refuses stale review, blocked status, malformed coordinates, nonpositive EAS or missing artefacts and existing output. Hashes protect accidental changes, not intentional forgery; retain run and review together. Synthetic data (whether real GRASS-derived or precomputed directions) require explicit `--allow-synthetic` for testing only and cannot declare regional applicability. If downstream PR #5 is run on synthetic records, never submit its RFFE request to a live service.

## 5. Synthetic component replay

The following requires Rasterio/Fiona/Shapely/NumPy/pyproj and the pinned Ryan checkout, **not GRASS**. The fixture generator writes synthetic rasters and enumerated D8 directions/accumulation; those are known topology oracles, not results calculated from the synthetic elevation surface. Run only into a new folder:

```bash
export PYTHONPATH="/approved/ryan-tools:$PWD/src"
python docs/tools/catchment-characterisation/native_replay.py --ryan-checkout /approved/ryan-tools --output local/replay_01
QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qgis_readback.py local/replay_01/run-clean
```

On Windows use QGIS's configured Python environment and prefix, not the portable venv. Readback script is a Linux headless example; QGIS desktop equivalent: open the listed layers, measure Cartesian projected area and length, centroid coordinates, inspect endpoints, sample raster at each path vertex and compare fixture oracle. This validates native QGIS/GDAL reading of persisted artifacts and profile/geometry measurements; **not** QGIS MCP, real GRASS routing or real-project acceptance.

## 6. Genuine native routing regression (executed)

In addition to the enumerated-D8 fixture above, actual GRASS GIS 8.4.1 and QGIS 3.40.6 were exercised on a generated nested valley (clean and depression-filled/fallback variants) and on a public Geoscience Australia DEM (30 m and 60 m). These are regression checks, **not project acceptance**. See the [native follow-up report](../../work/issue-7-catchment-characterisation.md#native-follow-up--2026-12-03) for source attribution, reproducible public raster preparation, expected results and limitations.

Use the same native venv and pinned checkout, with the absolute path to an approved working GRASS executable (review version before running). Example Linux commands in new output folders:

```bash
export PYTHONPATH="/approved/ryan-tools:$PWD/src"
GRASS=/approved/bin/grass
python docs/tools/catchment-characterisation/live_grass_replay.py --ryan-checkout /approved/ryan-tools --grass "$GRASS" --output local/live_01
for case in clean filled; do
  QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qgis_readback.py "local/live_01/$case/run" --grass-oracle "local/live_01/$case/qa/oracle.json"
done
python docs/tools/catchment-characterisation/public_reference_replay.py --prepared-dem /approved/public/ga-srtm-utm50.tif --ryan-checkout /approved/ryan-tools --grass "$GRASS" --output local/public_01
for case in 30m 60m; do
  QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qgis_readback.py "local/public_01/$case/run" --grass-oracle "local/public_01/$case/qa/oracle.json"
done
```

The replay scripts call existing native routing (no fixture-routing option), compare each basin against independent GRASS `r.water.outlet` from a copied mapset, exhaustively verify the longest route on the small fixture graph, independently integrate raw profile elevations, and write command logs and oracle receipts under each case's `qa/`. QGIS readback independently checks actual persisted geometry/profile and binds its verification to the run manifest through the oracle. The public replay requires the exact prepared fixture SHA-256; changed upstream imagery or a different GDAL encoding is not an exact replay. Use the standard native acceptance procedure for other terrain and set independent tolerances there. Exhaustive path checking here is an independent **small-fixture test oracle**, not a new production delineation algorithm.

### Optional diagnostic regression (executed)

In a new local folder, reproduce independently enumerated reference intersections, exact and disjoint/nested analytical area comparisons (portable pytest), reference and snap options independently, missing reference, blocked trial/primary, wrong CRS/IDs/geometry and malformed thresholds, manifest tamper rejection, and a real GRASS valley with independent masks for all six radius trials:

```bash
python docs/tools/catchment-characterisation/qa_replay.py --ryan-checkout /approved/ryan-tools --grass "$GRASS" --output local/qa_replay_01
QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qa_qgis_readback.py local/qa_replay_01/qa
QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qa_qgis_readback.py local/qa_replay_01/live
QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qgis_readback.py local/qa_replay_01/live --grass-oracle local/qa_replay_01/live-oracle/oracle.json
```

Omit `--grass` for precomputed fixture regression only; the real routing and trial-mask checks are then not run. On Windows use the configured QGIS Python environment. See the [work record](../../work/issue-7-catchment-characterisation.md) for actual measured test results.

## 7. Explicit local QGIS MCP/GRASS acceptance gate (project acceptance outstanding)

1. Record exact approved Ryan commit, GIS and GRASS version and environment, project CRS, layer data sources/rights, resolution, extent, coverage, datums and original input hashes. Run synthetic component and genuine GRASS replay and screenshot or export QGIS read-back evidence. Confirm QGIS loaded actual saved layers, not an old layer copy. For mixed CRS hold until #384 reviewed or documented pre-normalisation.
2. Select one authorised representative outlet (also one nested pair, mixed-resolution seam and a snap-sensitive culvert if available); record independent expected drainage direction, drainage divide and mainstream from hydrologist/manual delineation or survey. Use a broad analysis extent, not hydraulic footprint. Run **without** `--fixture-routing` and with real GRASS installed; retain command/version, outputs, stderr/stdout and timing. If GRASS absent or fails, stop; never invent directions. If using QGIS MCP, ask it to load these file outputs in an isolated project/temporary layer group, not overwrite existing project.
3. Independently delineate *one outlet at a time* with installed GRASS [r.water.outlet manual](https://grass.osgeo.org/grass-stable/manuals/r.water.outlet.html) on exactly the saved D8 map/grid. In a **copy** of the generated mapset, e.g. `grass <copied-mapset> --exec r.water.outlet input=d8_direction output=qa_basin coordinates=E,N`, then `r.out.gdal input=qa_basin output=<new-qa.tif> format=GTiff` through the same GRASS invocation. Check exact cell mask XOR zero after rasterising full catchment on the very same grid, predicted count × cell area, polygon area and independent QGIS centroid; export QA overlay. Do not use stream threshold basins or incremental multi-outlet output as a substitute.
4. Independently check maximum connected length using approved installed GRASS [r.accumulate add-on](https://grass.osgeo.org/grass-stable/manuals/addons/r.accumulate.html), once per outlet (its multi-outlet default segments paths at upstream outlets). Example in copied mapset: `r.accumulate direction=d8_direction format=45degree coordinates=E,N longest_flow_path=qa_lfp`; verify installed version/options before execution. Do not install an unapproved add-on; if absent independently trace and measure every competing connected headwater path in the identical D8 grid; retain evidence. Compare cell-centre path, endpoint, and length within 1e-7 m absolute or 1e-9 relative on identical geometry (different tied paths can have same length; compare each profile and record tie). Assess whether D8 inferred path is the method's actual mainstream; if unrepresentative block, not automatic approximation.
5. In QGIS inspect hillshade, drainage, all upstream edges and NoData, priority overlap and rank raster, terrain seam cross-sections, snap at visible inlet, source vs conditioned DEM. Extend terrain and re-run on a new grid if a drainage divide is truncated. Check area/length and EAS sensitivity to approved plausible resolution and snap alternatives; specify project tolerances beforehand, not inherited from numeric tests. Inspect nested full masks and supplied upstream IDs, never add full overlapping areas. For incremental reporting only calculate separate differences, conserving union. When suitable independent reference polygons exist, enable optional reference comparison and a bounded set of snap radii with project-defined review thresholds; inspect qa_review.gpkg in QGIS with the primary and source layers. Discrepancies, plausible alternative cells and failed trials remain separate from approval; do not choose the scenario solely for matching reference area.
6. Extract path vertices in order and sample the original analysis DEM using QGIS provider or `native:rastersampling`, independently check projected horizontal distances, raw heights, first point equals snapped point, last point near true divide, no gaps/duplicates; compute signed trapezoid integral in spreadsheet/Python, compare EAS 1e-9 relative or 1e-12 m/m numerical tolerance. Investigate downstream-rise segments and conditioned differences; no abs/minimum shift. Check transform original and centroid EPSG:4326 in QGIS; agree correct operation (synthetic check was 1e-8 deg, real source accuracy separate).
7. Record acceptance results separately (pass/fail/blocked; source/version/test commands, actual measurements, material limitations, screenshots/GPKG/CSV locations, reviewer and date). After engineering acceptance only, fill reviewed handoff and run PR #5 in offline mode; verify actual consumer headers/units/status and region evidence; pending PR #5 acceptance remains separate. Do not merge/promote until Ryan approves.

## Limitations

No dual CRS/vertical warp, hydro-enforcement, mapped-mainstream selection, multiple-flow directions, uncertainty prediction, remote service, production speed claim, or project-specific design judgement. Memory/cell budget and computational cost scale with DEM and number of points; test representative large basins. Tight conservative gates prefer a blocked result to incomplete area. Native scripts are outside the portable package/type-check boundary; separate component replay/readback is required. This workflow does not resolve upstream draft issues or claim TUFLOW DEM_Z agreement.

## 8. Project qualification and held-inclusive reporting (9 December 2026)

The earlier native and project evidence relates to earlier exact heads, not this revision. See the [work record](../../work/issue-7-catchment-characterisation.md) for the upstream reconciliation hold. Do not change the Ryan pin or enable mixed CRS simply because PR metadata says merged.

Default export remains a reviewed-only subset. For a local complete reporting inventory, use the same review CSV schema with only genuinely approved rows (or a header-only CSV when none are approved), and add `--include-held`:

```powershell
python -m improvement_opportunities.catchment_characterisation --run <sealed-run> --review <approved-subset.csv> --output <new-report-inputs.csv> --include-held
```

This retains all original IDs in original order. Unreviewed/blocked IDs carry ENGINEERING HOLD, original automated status, warnings and manifest SHA in geometry_source and slope_source; **all other fields are blank** except the ID. Never fill their missing numbers through rainfall enrichment or another join. Approved records retain original warnings in both evidence fields, even when the engineer has reconciled them. An invalid/stale/blocked approval in the supplied review still rejects the whole export. The return count is rows, not approved catchments. Declared optional reference/snap CSV and QA JSON must be in the sealed manifest; reviewed profile filename must belong to the selected ID. A review_evidence entry is a human attestation, not independently authenticated sign-off; document resolution of every material warning, or keep the ID held.

Exact PR #5 18-column schema is unchanged. Source inspection at cf0d2c33 shows blank region prevents Flavell calculation (MISSING_INPUT); blank area prevents RFFE request preparation (RFFE_INPUT_UNAVAILABLE). PR #5 preserves source columns in catchments.csv and Flavell calculation_records.json; PR #20 at b37173c6 reads them in the Catchments audit fields. Original warnings are **not** automatically event warning codes or prominent engineering-hold reasons on summary sheets; a coordinated downstream integration change is still required for those. Verify actual consumer and report results offline before acceptance. The reporting CSV is not a service submission.

### Independent project acceptance matrix

First record approved settings and numerical/physical criteria before looking at historic values. Compare independent raw-terrain results to historical RORB full catchments, paths and EAS only after sealing the primary run. Do not tune resolution, snap, fill, priority or terrain to maximise reference fit. Keep original and alternate outputs separate.

| Check | Independent procedure and tolerance |
|---|---|
| Terrain | Record each source revision, hash, original CRS/datum/epoch, units, accuracy, resolution, NoData mask, bare-earth/structure distinction and priority rationale (including ties); inspect the actual source rank and upstream margins. Same-XY samples from overlapping valid sources near seams, report counts, median signed, p95 absolute and max differences; retain nearest-cell versus interpolated sample convention. Adjacent cross-rank elevation differences alone include terrain gradients. No universal elevation tolerance; set from survey accuracy and drainage sensitivity. |
| Horizontal/vertical | Verify original survey delivery and coordinate operation, not just current tags; reject unsupported/missing/conflicting CRS or unit/datum evidence. Keep existing same-CRS restriction; no metadata relabelling or vertical shift. QGIS vs pyproj coordinate arithmetic target 1e-8 degree on the same operation; source accuracy separate. |
| Full boundary and centroid | Independent GRASS r.water.outlet on identical saved direction grid: zero mask XOR cells, exact integer count, positive matching accumulation; planar area agreement within max(1e-6 m², 1e-9 relative). Independently calculate centroid and distinguish projected planar versus ellipsoidal area/length. Compare historical boundary using signed area difference and IoU, not area alone. |
| Outlet | Verify surveyed inlet/control, original geometry rather than stale coordinate attributes; actual shift must not exceed declared radius plus 1e-8 m numerical allowance. Test bounded plausible radii on same immutable grid; inspect channel/tributary, competing cells, NoData and blocked trials; no alternative adoption without separate approval. |
| Mainstream | Independently verify maximum connected D8 path on identical grid and raw persisted vertices, outlet-first, entirely contained, no duplicated/reversed/discontinuous segment. Length tolerance max(1e-7 m, 1e-9 relative). For historic multipart paths measure gaps; never bridge automatically. Hydrologist reviews whether maximum D8 route is the method's physical mainstream. |
| Profile/EAS | Independently resample raw analysis DEM at saved vertices, check units and source precision, monotonically increasing outlet-first horizontal chainage, original and conditioned surfaces separately; compute signed trapezoid integral and 2I/L². Numerical EAS tolerance max(1e-12 m/m, 1e-9 relative); no abs/minimum normalization. Compare historical profile with same path, DEM and chainage where possible before assessing differences. |
| Nested/incremental | Verify full upstream containment and distinct snapped cells; compare each full basin independently, do not sum nested areas. Prove active RORB downstream connectivity and contributing membership before dissolving incrementals; retain alternative model versions. |
| Downstream | Run exact PR #5 and PR #20 offline in isolated checkouts. Confirm every held ID is retained with blank numeric inputs/flows, missing-input statuses and no RFFE request; inspect warning text and manifest linkage in detailed records/Catchments sheet. No fake sign-off or live service call. |

Physical screening values are not numerical tolerances. Suggested **discussion values only**, to be approved before the comparison: area absolute difference 5%, IoU 0.95 minimum, length difference 5%, EAS difference 10%. Any exceedance triggers investigation, not automatic rejection/adoption; agreement is not physical approval. Outlet allowance, terrain vertical uncertainty, acceptable resolution and mainstream definition are project-specific and require the responsible engineer. Evaluate absolute differences as well, especially near zero slopes.

### Local Codex/QGIS MCP prompt

In an isolated local checkout, resolve PR #14's exact current head, record it and confirm the required Ryan pin; read repository instructions and this README. Use the authorised QGIS workspace and existing DEMs, reporting outlets, full/incremental RORB catchments, mapped longest paths and historical EAS. Inventory sources/rights/datums/priority, predeclare settings and physical review thresholds. Independently delineate all outlets from DEMs before comparing historic data, never use reference polygons to clip or tune routing. Run native GRASS, reference comparison and snap sensitivity; independently check masks, areas, centroids, continuous contained longest paths, raw profile/EAS and same-location DEM overlaps using the matrix above. Compare historic sources on consistent units and measurement basis; retain alternate boundaries and blocked trials. Diagnose discrepancies without forcing agreement. Run portable tests and actual PR #5/PR #20 offline using held-inclusive handoff; do not manufacture reviewer approval. Record exact heads, commands, actual versions, tolerance results, differences, QA warnings, status and remaining engineering decisions in a new local Project_Validation_Report.md plus CSV/GPKG/manifest evidence. Keep all data local; do not modify original project, submit live requests, merge or promote. If native or integration tests fail or cannot run, record them as blocked, not passed.
