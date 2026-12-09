# Work item: outlet catchment characterisation and regional handoff

- Issue: [#7](https://github.com/phantom-branch/improvement-opportunities/issues/7). Explicit user assignment, 3 December 2026. No new IMP ID. Target incubation/review only; Ryan retains engineering approval and promotion authority.
- Branch: `feat/issue-7-catchment-characterisation` from improvement-opportunities main `1ce4787b20cec8e0ffa0c9cf56a3c13e5171c797`; scoped fork PR targeting main, not stacked on PR #5. No edits to upstream Ryan Tools or shared/root files, register, CI, dependencies or package exports.
- Owned: `src/improvement_opportunities/catchment_characterisation/`, `tests/catchment_characterisation/`, `tests/fixtures/catchment-characterisation/`, `docs/tools/catchment-characterisation/`, this record. No overlap with improvement PR #2 (register), #3 (RORB planning), #5 (regional-flow) as reviewed; #5 consumer schema is a contract dependency only. Merge independently after approval; recheck contract after #5 changes. No release/promotion or issue closure.
- Benefit: repeatable reviewed geometry inputs for regional methods, without creating competing DEM, D8 or watershed algorithms.

## Capability review and integration decision

Reviewed actual current main (local public checkout) of [Ryan Tools `575409ad`](https://github.com/Chain-Frost/ryan-tools/commit/575409ad2a3f0be69ebdd052b54b8fd4aeec2480), its AGENTS/initialiser README and source APIs. Also retrieved branches and read the actual work records/changed files for the following active PRs on 3 December:

| Existing implementation / active work | Actual scope, gap, disposition |
|---|---|
| `functions/gdal/terrain_mosaic.py::compose_terrain` | Highest-priority valid pixel with bilinear warp, source index; use directly on broad upstream extent. Missing CRS not assumed; same horizontal CRS only in bridge. |
| `orchestrators/tuflow/initialiser/grass_runner.py::process_terrain` | GRASS SFD `r.watershed -s` and optionally `r.fill.dir`, exports direction/accumulation/conditioned DEM. Reuse rather than rebuilding. Full live stage unexecuted here. |
| `functions/hydrology/d8.py::contributing_cells`, `catchments.py::delineate_outlet_catchments` | Returns full point polygon, area, snapped cell, status; no full path. Existing edge, NoData and cycle tests; use with no partial/clips. `catchment_workflow.build_catchments` stages private temporary rasters and branches point vs AOI; not enough persisted evidence/whole-path handoff by itself. |
| `catchments.py::delineate_inflows` | Exterior partition for each AOI-entry edge and maximum connected D8 path, using private topological DP; reuse **public** API with a strictly interior single-cell square at confirmed outlet. Union and area checks plus max entry path bridge gap. Do not import private DP or sum AOI/reach local areas. `headwater_extensions` selects largest accumulation branch, not longest; not used. |
| `functions/hydrology/profiles.py::equal_area_slope` | Maintained outlet-referenced signed m/m. Called by Ryan for each AOI entry; independent trapezoid oracle verifies result; use raw unconditioned analysis elevation, actual spacing. Legacy `ryan-scripts/hydrology-python/EAS.py` core x km/z m gives m/km but subtracts minimum not outlet (wrong if depression); inline unit comment and final /1000 test disagree. Not used or copied. |
| [Ryan PR #382](https://github.com/Chain-Frost/ryan-tools/pull/382), head `04170ed31eaf2ee5faedb1b291952c524db74694`, draft/open | Read-only persisted D8/DEM QA: local and cumulative area, entry partitions, maximum path/signed slope, downstream attribution and exclusion/domain verification. Owns #243/#245; useful for future review, not merged; does not supply a general outlet mainstream exporter. No duplication of routing/exclusion engine or dependency on draft/private helpers. |
| [Ryan PR #376](https://github.com/Chain-Frost/ryan-tools/pull/376), head `dc46f552dae8a3250140ec1fd557c4cf58d2c27f`, draft/open | Shared terrain crop engine for hydraulic footprint, source priority/masks/coverage. Separates full upstream hydrology DEM from cropped hydraulic terrain. No use of model extent or attempt at DEM_Z equivalence. |
| [Ryan PR #384](https://github.com/Chain-Frost/ryan-tools/pull/384), head `de4e92ed49a7f473e6b5ff46fac1fbf2654efa00`, draft/open stacked on #376 | Horizontal reprojection guard: reject compound/3D warps and suppress vertical shifts. Representative evidence deferred (#266; #244/#312). Current bridge restricts DEMs to same 2D metre CRS, do not silently warp mixed sources or claim that PR's qualification. |
| Ryan MCP and QGIS | Ryan repository contains QGIS native/MCP acceptance tests; local QGIS MCP not exposed in this environment. Headless QGIS 3.40.6 installed and actually exercised; GRASS executable absent (QGIS Processing list had sampling/points algorithms but no native watershed provider exposed). No project-layer interaction or local MCP execution claimed. |
| PyTUFLOW/PyRORB | Ryan initialiser calls PyTUFLOW for active TGC terrain and project model assembly; this is independent reporting point/DEM workflow with no TGC/CATG input, model generation or solver. No need to duplicate those models or take them as runtime dependencies. |
| [Improvement PR #5](https://github.com/phantom-branch/improvement-opportunities/pull/5), head `cf0d2c33d722a2b35d146565d16908239f6b4159`, open, unmerged | `regional_flow.methods.INPUT_FIELDS`, `workflow.read_catchments`, `rffe_request` verified against its actual fork branch. Exact 18 fields including coordinates EPSG:4326, geometry/slope evidence, length km and EAS m/km. Output separate review-only CSV, no import dependency/new schema/shared changes, no live requests. |

Ryan Tools uses Sustainable Use License v1.0 (internal business or personal/noncommercial use limitations and redistribution notices). Code only calls separately obtained approved existing APIs; no upstream code/dependency redistribution; synthetic fixtures independently constructed. Native dependencies remain separately supplied, no runtime dependency changes. Portable verification formula independently derived from primary method description and checked against Ryan output; no published coefficients or client data copied. This repo has no selected public redistribution licence; owner must review distribution terms before promotion.

## Method and assumptions

Read [README](../tools/catchment-characterisation/README.md) for input contract, detailed method, artefacts, QA and native acceptance. References: Ryan Tools pinned source paths above, [GRASS 8.5 r.watershed](https://grass.osgeo.org/grass-stable/manuals/r.watershed.html), [r.water.outlet](https://grass.osgeo.org/grass-stable/manuals/r.water.outlet.html), [r.accumulate](https://grass.osgeo.org/grass-stable/manuals/addons/r.accumulate.html), [Ladson (2017) EAS derivation](https://tonyladson.wordpress.com/2017/03/04/on-the-calculation-of-equal-area-slope/) including NZ 1980 equal-area diagram and McDermott & Pilgrim 1982. Use planar projected metre geometry and raw elevations all in common documented vertical datum; signed integral above outlet datum (not minimum). Actual D8 longest path is a **proxy candidate** for method-specific mainstream, not a claim that grid-centre path equals mapped channel to divide. No unreviewed extrapolation or automatic repair. See [oracle derivations](../../tests/fixtures/catchment-characterisation/README.md).

## Initial validation report — 2026-12-03

Historical initial results; the actual native GRASS and public-terrain regression below supersedes the initial GRASS hold.

Initial run environment Linux; Python 3.12.16 portable + Rasterio 1.5.2 (GDAL 3.12.2), NumPy 2.5.5, Shapely 2.2.0, Fiona 1.10.1, pyproj 3.8.0 (PROJ 9.8.1). QGIS 3.40.6-Bratislava on system Python 3.13.5 (system GDAL 3.10.3). No GRASS executable, no QGIS MCP access, no approved representative project dataset. Tests used synthetic-only data. Raw synthetic derived runs remain local, reproducible using generator, not committed as generated binary assets.

### Portable suite

From checkout root in isolated venv:

```bash
python -m pip install -e '.[dev]'
python -m pytest -q
python -m ruff format --check .
python -m ruff check .
python -m pyright
python -m build
```

Actual results: complete applicable suite **34 passed** (pytest 9.2.0; 33 added tests + baseline smoke), Ruff 0.16.6 format/lint pass, strict Pyright 1.1.414 zero errors/warnings, build 1.6.1 produced sdist and wheel. Repository Python 3.11 hosted CI baseline is not this local environment; no claim of 3.11 run. Portable suite includes irregular/reversed/depressed/negative/flat profiles, datum offset invariance, duplicate/invalid chainage and ID, exact unit mapping, missing/ineligible geometry/profile, invalid coordinate, stale review hashes, tampered profile, empty evidence, and overwrite refusal. Test fixture stubs exercise export logic only (not real GIS).

### Native GIS components (actual execution)

Install separately in disposable local venv: `python -m pip install numpy rasterio shapely fiona pyproj`. Actual commands (relative sibling checkout):

```bash
export PYTHONPATH="$(realpath ../ryan):$(realpath src)"
python docs/tools/catchment-characterisation/native_replay.py --ryan-checkout ../ryan --output local/replay-contract
QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qgis_readback.py local/replay-final/run-clean
```

The former used real pinned Ryan Tools source + actual Rasterio/GDAL/Fiona/GEOS I/O. Both analytical areas/lengths and known QA defects checked; 12 cases passed: clean, edge, unresolved NoData, negative EAS, duplicate snap, reviewed snap, zero tolerance rejection, negative accumulation, datum mismatch, conflicting CRS declaration, NoData metadata mismatch and non-metre z units. The latter executed actual QGIS providers independently on the clean prior replay, testing GeoPackage geometry, area, length, projected centroid, outlet-to-headwater orientation, nested intersection, raw DEM vertex sampling and independently transformed lon/lat. QGIS returned 0 and confirmed rank 2 at fallback cell. Nonfatal Qt runtime directory/netlink warnings did not affect checks. Native replay is distinct from physically deriving direction from the DEM; explicitly enumerated D8/accumulation synthetic input is not a GRASS output.

| Check | Expected independent | Measured | Outcome |
|---|---:|---:|---|
| DOWN full polygon | 600 m² | 600 m² | pass |
| UP full polygon | 400 m² | 400 m² | pass |
| Nested intersection | 400 m² | 400 m² | pass; full areas must not be summed |
| DOWN longest distance | 20+2√200 m | 48.2842712474619 m | pass |
| UP longest distance | 2√200 m | 28.284271247461902 m | pass |
| DOWN EAS | 2(20+6√200)/(20+2√200)² m/m | 0.08994949366116653 | pass |
| UP EAS | 1/√200 m/m | 0.07071067811865475 | pass |
| DOWN centroid | (500000+250/6,7600100−260/6) | (500041.6666666667,7600056.666666667) | pass |
| UP centroid | (500040,7600065) | (500040,7600065) | pass |
| DEM priority/fallback | first-source 5 + second-source 1 DOWN cells | correct; QGIS samples rank 2 at branch | pass |
| Endpoint samples | DOWN [100,101,102,103,104]; UP [102,103,104] m | exact | pass |
| Coordinate transform | QGIS vs pyproj EPSG:4326 within 1e-8 deg | checked | pass |
| Incomplete edge / unresolved NoData | both blocked | both blocked; explicit reason | pass |
| Signed-negative DOWN / duplicate | block affected records, retain diagnostics | negative −0.28137084989847605 and blocked; DOWN/DUP blocked | pass |
| Approved physically shifted snap | shift exactly 2 m; warning | 2 m; warning | pass |
| Unapproved shift / negative count | block | blocked with explicit reasons | pass |
| Metadata mismatch | failure before output folder creation | all four invalid metadata configs refused | pass |

All checks numerical tolerance rationale in oracle README. Actual value of the synthetic signed slope is intentionally steep and unsuitable as a project estimate. No native QGIS MCP, live GRASS, native Windows, representative large mixed DEM, TUFLOW or engineering acceptance claimed.

### PR #5 integration (actual unmerged branch)

Created reviewed *synthetic test-only* copy of template from clean run (reviewer "Synthetic integration harness", region other, explicit no-applicability evidence). Ran:

```bash
python -m improvement_opportunities.catchment_characterisation --run local/replay-final/run-clean --review local/synthetic-review.csv --output local/pr5-input.csv --allow-synthetic
mkdir -p local/pr5-checkout
git archive review/pr5 | tar -xf - -C local/pr5-checkout
PYTHONPATH="$(realpath local/pr5-checkout/src)" python -m improvement_opportunities.regional_flow --inputs local/pr5-input.csv --output local/pr5-integration
```

Here `review/pr5` resolves to fork head cf0d2c33. Exact header accepted, export two rows (0.0006 / 0.0004 km², 0.0482842712474619 / 0.0282842712474619 km, 89.94949366116653 / 70.71067811865476 m/km). No region fabricated. Actual consumer produced 36 event rows: 24 UNSUITABLE_REGION and 12 RFFE_NOT_IMPORTED, 2 offline RFFE request rows. No network request, no hydrological flow estimate or service result. Verify data mapping again on integrated #5 changes. No production licence/engineering acceptance inferred.

## Initial completion, acceptance and promotion

- Assigned portable implementation/qualification and synthetic native-component validation completed. README, methodology, standard input, provenance, test and exact consumer handoff delivered. Direct runtime dependency on approved pinned Ryan checkout and native GIS tools remains. Current native scripts are local optional entry points (not shipped as portable wheel); future API integration belongs with Ryan.
- Outstanding: actual full DEM→GRASS routing on approved native setup, QGIS MCP use, authorised representative downstream/upstream project comparison/independent GIS results and any approved mixed-CRS work, large-area performance, reviewer acceptance of inferred path as mainstream, regional applicability, Python 3.11 hosted CI. Native acceptance steps are explicit in README. Hold production/review-signoff until completed; no merge or promote without Ryan's explicit approval.
- Owner/local Codex: execute the native acceptance with authorised data and preserve command evidence; compare actual geometry/routing and method-appropriate mainstream; inspect source licences. Reconcile Ryan PRs #382/#376/#384 after their actual merges and rerun affected checks before updating pin. Review with Ryan; then integrate #5 schema and eventual native promotion as separately reviewed issue-linked PR. Keep #7 open.


## Native follow-up — 2026-12-03

**Actual execution:** Linux native GRASS GIS 8.4.1, QGIS 3.40.6-Bratislava (system GDAL 3.10.3), Ryan Tools unchanged at `575409ad2a3f0be69ebdd052b54b8fd4aeec2480`. QGIS MCP and representative authorised project data were still unavailable. The GRASS executable was initially missing; fetched the [official Debian trixie grass-core 8.4.1-1 amd64 package](https://deb.debian.org/debian/pool/main/g/grass/grass-core_8.4.1-1_amd64.deb) (SHA-256 `2803fb8d2fd3e66f921e269275be4955c0c7d55e4c5a9addb69d9436f9bb53b4`, matched Debian repository Packages metadata), extracted with `dpkg-deb -x` to an isolated ignored folder, invoked through a local wrapper setting GISBASE to the extracted usr/lib/grass84, GRASS_PYTHON to /usr/bin/python3, and LD_LIBRARY_PATH to GISBASE/lib. No system installation or binary redistribution. `grass --version` and actual GRASS commands succeeded. The README describes replay with an independently supplied approved executable.

### Actual native synthetic DEM routing — pass

`live_grass_replay.py` generates a 61×61, 10 m grid nested valley, once with no conditioning, once with a deliberately lowered pit and one coarse 20 m DEM fallback cell within the downstream basin. Ryan's existing `process_terrain` invokes actual GRASS `r.watershed -s` (and `r.fill.dir` for filled variant). No precomputed directions, no substituted mock. Each result compared against independent per-outlet `r.water.outlet` using a copy of the generated mapset; rasterised polygons match exactly (XOR zero). Exhaustive traversal of every contributing cell on the same D8 grid confirms the reported route is one of the actual longest routes to each outlet. QGIS providers independently verify persisted area, length, centroid, nested overlap, raw profile samples and signed EAS; the QGIS check is bound to the oracle and manifest hashes.

| Case / outlet | Cells | Full area m² | Longest m | EAS m/m | Profile samples | Mask XOR |
|---|---:|---:|---:|---:|---:|---:|
| Clean DOWN | 916 | 91,600 | 396.984848098 | 0.207206552625 | 32 | 0 |
| Clean UP | 287 | 28,700 | 222.132034356 | 0.255700376550 | 17 | 0 |
| Filled DOWN | 916 | 91,600 | 396.984848098 | 0.205302962723 | 32 | 0 |
| Filled UP | 287 | 28,700 | 222.132034356 | 0.255700376550 | 17 | 0 |

Two equal-length longest paths were found for each synthetic outlet; selected path belongs to the tie set. Nested intersection exactly 28,700 m². Filled DOWN had maximum conditioning change 13.5 m, one rank-2 cell within contributing area and warning flags for mixed seam, downstream-rise/depression and conditioned routing vs raw profile. Raw DEM sampled, not conditioned elevations; EAS is therefore correctly different. First fixture attempt placed the fallback hole outside the verified basin; the test correctly failed its rank-2 contributing-area assertion. Hole relocated inside the independently verified basin, same assertion rerun and passed. No production algorithm altered to pass.

New `synthetic_data` manifest/config flag distinguishes invented terrain from public/project terrain even when GRASS was actually run. Default exporter blocks invented terrain; explicit test-only opt-in required and regional applicability forbidden. Actual unmerged PR #5 head cf0d2c33 accepted two live-routing synthetic rows after test-only opt-in (36 event rows: 24 UNSUITABLE_REGION, 12 RFFE_NOT_IMPORTED; two offline RFFE request rows). No live requests or estimates. Precomputed 12-case contract regression still passes.

### Actual public-terrain reference and sensitivity — pass computationally, review sensitivity

**Source / attribution:** © Commonwealth of Australia (Geoscience Australia), *DEM SRTM 1 Second 2024* [service metadata](https://services.ga.gov.au/gis/rest/services/DEM_SRTM_1Second_2024/MapServer/info/iteminfo), [public service](https://services.ga.gov.au/gis/rest/services/DEM_SRTM_1Second_2024/MapServer), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source DEM vertical datum EGM96 (not AHD), per GA 1-second SRTM-derived DEM User Guide v1.0.4. Accessed 2026-12-03. Public bare-earth elevations transformed horizontally and resampled; results are derived QA measurements, not GA hydrology products. Neither source nor derived raster binaries committed.

Exact WCS 1.0.0 coverage 1 request (public Pilbara subset; no project coordinate disclosure), and preparation used system GDAL 3.10.3:

```bash
curl --fail --location 'https://services.ga.gov.au/gis/services/DEM_SRTM_1Second_2024/MapServer/WCSServer?service=WCS&version=1.0.0&request=GetCoverage&coverage=1&CRS=EPSG:4326&BBOX=118.0,-22.5,118.15,-22.35&WIDTH=540&HEIGHT=540&FORMAT=GeoTIFF' -o ga-srtm.tif
gdalwarp -s_srs EPSG:4326 -t_srs EPSG:32750 -novshift -tr 30 30 -tap -r bilinear -dstnodata -9999 -co COMPRESS=DEFLATE ga-srtm.tif ga-srtm-utm50.tif
sha256sum ga-srtm.tif ga-srtm-utm50.tif
```

- Downloaded 540×540 Float32, 291,600 finite cells, 666–1213 m, SHA-256 `7393226cd61d86014e488d32174584e3a2542fc514db35c9e88de48b17b00ac1`.
- Prepared 557 rows × 519 columns, 30 m EPSG:32750 (WGS 84 / UTM zone 50S), SHA-256 `3117511f87451327ce6a3819539e68cca51d7d5e822f07ab5975aedb09198b43`. Horizontal-only reprojection; no vertical shift, EGM96 retained. Native pipeline consumes one already-normalised DEM, not mixed-CRS qualification. WCS is live; a different hash is **not** an exact reproduction. Script checks prepared hash before use.
- Deliberately selected reporting-like QA points from exploratory public DEM routing: downstream accumulation 2,000–5,000 and at least 80-cell margins, nearest grid centre with deterministic tie; upstream trace chosen using largest-accumulation predecessor until ≤ half. DOWN (610425,7520295), UP (609675,7519305), metres EPSG:32750. Not surveyed, gauged, prescribed or customer project points. Both resolutions use these same originals. 30 m baseline zero snap, 60 m variant maximum 45 m, actual shift 21.2132 m per point. Both unconditioned; no review handoff filled for real reference.
- Executed `public_reference_replay.py` and QGIS native readback for both cases as given in README. Independent GRASS masks exactly equal polygon masks; brute longest paths unique at both resolutions and confirmed by QGIS. UP wholly nested in DOWN. 30 m profiles both flag adverse segments; 60 m flags outlet snapping. All retain inferred-mainstream and nested full-area warnings.

| Grid / outlet | Cells | Full area km² | Longest m | EAS m/m | Samples | Mask XOR |
|---|---:|---:|---:|---:|---:|---:|
| 30 m DOWN | 2,386 | 2.1474 | 3356.467529817 | 0.044835852504 | 93 | 0 |
| 30 m UP | 1,008 | 0.9072 | 1540.660171780 | 0.143111364356 | 42 | 0 |
| 60 m DOWN | 618 | 2.2248 | 2957.056274848 | 0.054451279894 | 42 | 0 |
| 60 m UP | 302 | 1.0872 | 1498.233764909 | 0.145721094794 | 21 | 0 |

60 m vs 30 m combined **grid and snapping sensitivity** (cannot isolate the effects): DOWN area +3.60%, length −11.90%, EAS +21.45%; UP area +19.84%, length −2.75%, EAS +1.82%. Material; do not infer interchangeability of resolutions or accept a coarse grid on this basis. Native computational agreement on the same D8 grid is not independent physical truth, nor validation of method mainstream or regional applicability. This single open terrain example is not representative large-area/client acceptance.

### Updated status and evidence

Final portable test suite 36 tests, including two additional synthetic marker cases. See original test commands above. Four actual DEM-to-GRASS/QGIS cases completed, plus original 12 precomputed component/contract cases. Replay scripts save full QA command logs and oracle/QGIS receipts in local outputs; the numerical results above are recorded independently of disposable local folders. No confidential inputs, generated raster/mapsets, GRASS binaries or actual project files uploaded. See README §6 for exact replay and §7 for remaining project acceptance.

**Outstanding gates:** actual local QGIS MCP/project execution and hydrologist/manual delineation against authorised representative field data including an approved seam, culvert snap, large-area extent/performance, and method-specific mainstream acceptance. Approved mixed CRS/vertical harmonisation, PR #5 integration on eventual merged versions, native Windows environment and hosted CI still need verification. No production approval, merge, promotion or issue closure; Ryan's approval is required.

## Optional reference and snap-review QA — 2026-12-03

Assignment: extend the existing draft PR #14 (head before change `8fbcc9c721658c2256388bb109df13dd8c9b04b7`) with optional independent reference comparison and outlet-radius sensitivity. Main verified at `2df01c8a1a97341e50eb3283ca559bf3ada18cee`; isolated branch from that draft, same owned tool/package/test/work-record paths, no shared changes or consumer edits. Inspected other open PR filenames (3, 5, 11, 12, 13, 16, 19, 20); no overlap. Ryan #382/#376/#384 remain open and unmerged at the inspected heads; verified the actual pinned public point-delineation API and retained the existing pin. No new routing/delineation implementation or dependency.

An authorised local review provided evidence of Windows native GRASS and live QGIS MCP execution on the **previous** draft head, with computational agreement but unresolved physical delineation, snap and mainstream discrepancies. That evidence is confidential: no report, project names, coordinates, amounts, paths, source metadata or outputs are included here. The new QA implementation responds to the generic gap that a mathematically complete D8 basin can differ from an intended catchment. The earlier local project evidence does not qualify the new diagnostic revision.

### Design and acceptance criteria

- Optional reference snapshot is a single GeoPackage layer in the same 2D projected metre CRS; exactly one valid full polygon per supplied matching ID. User must document full upstream membership and revision, independently of routing; no clipping, snap selection, or automatic correction based on reference. Missing reference is explicit; duplicate/unknown ID, wrong CRS, malformed geometry/config and non-closed snapshot are preflight errors. Input snapshot SHA-256 is checked before/after reading and at output seal.
- Compare same-CRS planar R/D/intersection; independent arithmetic derives signed area difference, IoU, union, extra/missed/symmetric difference plus outlet-to-reference distances. Both user-supplied limits required, no default numerical acceptance criteria. A matching area can still have zero overlap. Both limits and actual outside-reference points produce review warnings, not a statement about which geometry is right.
- Optional radius scenarios use the pinned Ryan `delineate_outlet_catchments` API on the same validity mask, raw DEM and already computed directions/accumulation. Include unchanged primary radius and up to eight explicitly provided radii, check full/positive count, polygon area and actual shift. Distinct cells, blocked trials, missing primary and material area/shape effects are explicit. Trial-only complete one-cell basins do not imply usable mainstream. The tests do **not** enumerate every possible cell in a radius, run a new routing algorithm, derive EAS for trial areas or approve any trial. No snap is changed; no trial in the reviewed handoff.
- `reference_comparison.csv`, `snap_sensitivity.csv`, `qa_review.gpkg` and `qa_diagnostics.json` are optional sealed artifacts in the existing manifest; bridge/QA/arithmetic hashes and settings retained. Primary characteristics and review template schema unchanged; optional warnings only. All diagnostic rows have physical acceptance UNVERIFIED and within-limits status does not imply approval. Existing BLOCKED rows cannot be unblocked by diagnostics. Reviewer must document resolution of discrepant warnings to use the existing signed handoff. See README contract, equations, outputs and local replay.

### Actual verification

Linux Python 3.12.16, pytest 9.2.0, Ruff 0.16.6, Pyright 1.1.414, build 1.6.1; Rasterio 1.5.2, NumPy 2.5.5, Fiona 1.10.1, Shapely 2.2.0, pyproj 3.8.0. Actual GRASS GIS 8.4.1 isolated Debian package with the same package SHA-256 recorded above; QGIS 3.40.6-Bratislava native headless system Python (not the user's QGIS MCP). First attempt at reconstructed wrapper pointed to a nonexistent bin/grass; corrected to Debian extracted usr/bin/grass and version/actual invocation succeeded. No system installation or binaries committed.

- Portable tests **54 passed**, including 18 new hand-derived area arithmetic cases (partial overlap, equal areas/disjoint, nesting/sign, equality at declared limit, invalid areas/limits). Ruff, strict Pyright, sdist/wheel, Git diff checks pass.
- Original `native_replay.py`: all 12 component/contract cases passed with optional diagnostics omitted, plus actual original clean/filled GRASS replays passed (independent masks/maxima/EAS; no optional QA). New `qa_replay.py`: exact unchanged baseline characteristics vs optional QA (warnings excepted); independent reference-only and snap-only runs; tampered diagnostic CSV rejected by existing manifest verifier; eight malformed settings/feature cases correctly refused before output; strict edge, negative count and no-snap trial gates retained.
- Invented enumerated 10 m D8 fixture, DOWN derived 600 m²; separately constructed reference 400 m², I=300, U=700, extra=300, missed=100, symmetric difference=400 m², +50% and IoU=3/7, all exact within floating numerical tolerance. UP reference exact (400 m², IoU=1). At radii 0/10/20 m DOWN areas 600/700/700 m²; UP 400/500/600 m². Primary unchanged. An invented off-channel outlet yields unusable one-cell primary (BLOCKED; blank primary area), area-only diagnostics 100/600/700 m²; none promoted, only other eligible original ID in template. Missing reference and unavailable comparisons explicitly retained. Declared fixture limits 10% / 0.9 are test values, not recommended design tolerances.
- Actual GRASS DEM-derived synthetic valley with independent primary checks and all six trial-mask XOR=0 via native `r.water.outlet`. DOWN radii 0/10/20 m yielded 916/959/1002 cells, 91,600/95,900/100,200 m²; UP 287/322/359 cells, 28,700/32,200/35,900 m². UP at 10/20 m exceeds synthetic limits; DOWN 20 m area changes +9.3886% and IoU 0.91417 (within synthetic limits, still unverified). Deliberately tiny reference is 100 m² wholly within DOWN; IoU=1/916. This is an intentional mismatch, not physical truth.
- Native QGIS `qa_qgis_readback.py` reopened and independently verified 6 precomputed reference/snap trials, 6 blocked-primary scenario trials (area only), 3 successful/1 blocked negative-count scenario trials, 6 genuine GRASS trials, and the isolated reference-only (2 references) / snap-only (6 trials) cases. Reference union/intersection/extra/missed/symmetric difference, outlet distances, trial geometry/points/area and primary-relative IoU checked. Original primary live QGIS readback also passed on the new live run. No native project data used for these new tests.

Reproduction from the repository root in isolated native venv:
```bash
export PYTHONPATH="$(realpath ../ryan):$(realpath src)"
python docs/tools/catchment-characterisation/native_replay.py --ryan-checkout ../ryan --output local/replay-after-qa
python docs/tools/catchment-characterisation/qa_replay.py --ryan-checkout ../ryan --output local/qa-replay-final --grass local/grass-runtime/grass
for run in qa blocked-primary qa-negative_acc live reference_comparison snap_sensitivity; do
  QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qa_qgis_readback.py "local/qa-replay-final/$run"
done
QT_QPA_PLATFORM=offscreen /usr/bin/python3 docs/tools/catchment-characterisation/qgis_readback.py local/qa-replay-final/live --grass-oracle local/qa-replay-final/live-oracle/oracle.json
python docs/tools/catchment-characterisation/live_grass_replay.py --ryan-checkout ../ryan --grass local/grass-runtime/grass --output local/qa-regression-original-native
```

**Scope and limits:** reference/snap diagnostic implementation and synthetic native qualification completed. Project owner/local Codex to configure independently verified full reference geometries and plausible radii/limits for a new run on this revision, reconcile real physical discrepancies, survey/outlet and method-specific mainstream, and preserve review evidence. Wider same-location DEM seam/source-quality QA, native performance/cache improvements, horizontal/vertical harmonisation and downstream integration remain separately held/not addressed in this scoped change. No production/merge approval, no public project data, no issue closure or Ryan Tools promotion.

## 9 December 2026 — project qualification and downstream hold checkpoint

Assigned under issue #7, IMP-053/IMP-008; existing draft branch only, original head b76aa52cde7adc8083f12fa0c74560cd304877ac. Current improvement main e7e89b5bc38e181a85d8519cde0bc4b69e3d3ee5. Read repository AGENTS, development/parallel-development and active work/register references; keep code/test/docs within #7 ownership, no PR #5/#20 or shared changes. Review earlier native and confidential local project evidence: computational reproduction did not certify intended drainage, outlet, full reference lineage, source survey datums or inferred mainstream. No project information, results or report copied here.

Upstream [#376](https://github.com/Chain-Frost/ryan-tools/pull/376), [#382](https://github.com/Chain-Frost/ryan-tools/pull/382), [#384](https://github.com/Chain-Frost/ryan-tools/pull/384) are marked merged. However GitHub returned current Ryan main 922927a26bad1272d7a008109c289f2b6e471f2f and compare of recorded merge commits 1301e9114cb04cde717c9c1b1f24d102bb0964df, e54a4fd825f02e0b927cb63b9e4516aced1e67c8, 410c70bb575ba62abb2904c41d71fd2396c06a93 against main reports diverged for each. Current-main engineering_verification.py and terrain-horizontal-crs-qualification.md fetches returned 404. Current main and previous pin return identical blobs for terrain_mosaic.py (92bdf5cf), catchments.py (ae94e9eb), grass_runner.py (f107b5b1), profiles.py (fac32a5c). Reviewed PR patches: #376 is native hydraulic-footprint preparation, not hydrological cropping; #382 verifies persisted AOI/reach routing with its own schema; #384 adds horizontal CRS guard and vertical-shift suppression. Do not assume those changes reachable on main, import private verification routines, duplicate routing, or change the already tested pin. Ask upstream owner to reconcile refs and verify actual source ancestry, then requalify native APIs and mixed CRS separately.

Gap: existing reviewed-only export drops held IDs, and warning text is absent from its provenance strings. Add optional held-inclusive export using existing exact 18 fields, no new dependencies or consumer schema. Held rows have only ID, geometry and slope provenance including original warnings and ENGINEERING HOLD; no numbers, region or coordinates. Normal selected approval validation unchanged, cross-ID profile references rejected, optional QA CSV/JSON declarations must be sealed. The existing reviewer evidence remains a human attestation, not a verification of physical truth. PR #5 source at cf0d2c33 and PR #20 at b37173c6 inspected: missing region/area gates prevent calculation and request respectively; source columns survive detailed outputs. Event-level hold code and prominent report summary warning propagation need coordinated integration; not implemented here. No live requests.

Actual checks in this environment: direct Git checkout failed DNS; no full repository checkout, Ruff, Pyright, build or GRASS available. Reconstructed portable module from connector source and ran Python 3.13.5 pytest against eight new focused synthetic file-contract cases (8 passed). Test text matched the proposed test content by length and FNV checksum. Reconstructed source differs slightly in textual length from connector source, so do not claim an exact-head full-suite pass or byte-identical tree. Hosted CI and exact-head local re-run required. New code has not been run against the actual PR #5 or PR #20 executables, native QGIS/GRASS or a representative project in this session. See README §8 for independent validation matrix, suggested screening thresholds (not approved), local Codex prompt and outstanding decisions. Previous 54-test CI evidence belongs to b76aa52c; [run 47063525845](https://github.com/phantom-branch/improvement-opportunities/actions/runs/47063525845) completed successfully.

Remaining: obtain verified upstream main ancestry and approved pin update, independently review DEM overlaps/coverage and survey metadata, resolve physical basin/outlet/path disagreements, run this exact revision in actual Windows/QGIS MCP, test held-inclusive consumer/report integration and explicit event-level QA visibility, assess performance and approve project settings and physical tolerances. No new native seam audit implementation, performance optimisation or project-specific acceptance claimed. Keep #7 open, PR #14 draft; no merge or promotion without Ryan approval.
