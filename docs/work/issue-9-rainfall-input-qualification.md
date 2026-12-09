# IMP-037 / Issue #9 — rainfall input qualification

- [Issue #9](https://github.com/phantom-branch/improvement-opportunities/issues/9); implementation explicitly requested 2026-12-03. Owner acceptance pending.
- Independent branch: `feat/issue-9-rainfall-input-qualification` from `main` at
  `1ce4787b20cec8e0ffa0c9cf56a3c13e5171c797`.
- Owned paths: this file, `docs/tools/rainfall-input-qualification.md`,
  `src/improvement_opportunities/rainfall_inputs/`,
  `tests/rainfall_inputs/`, `tests/fixtures/rainfall-inputs/`.
  No shared/root/config/CI/register changes.
- Reviewed open improvement-opportunities #2 (register), #3 (RORB planning)
  and #5 (Pilbara regional flow, head `cf0d2c33d722a2b35d146565d16908239f6b4159`).
  Independent paths and no merge dependency. No changes to PR #5 or its schema.
- Ryan Tools main `575409ad2a3f0be69ebdd052b54b8fd4aeec2480`,
  #370 head `bfa41c8f1dd1b327f24f0757b159c4dd1ab6a7cc`; #369 open,
  #351 merged. No changes to Ryan Tools or other worktree. #370 data delivery
  and #369 provider qualification are external dependencies, not merge
  prerequisites for this bounded offline intake. Review by Ryan before merge
  or promotion. Independent target remains current main.

## Reuse and decision record

| Reviewed actual existing source | Reuse / decision |
| --- | --- |
| [#351](https://github.com/Chain-Frost/ryan-tools/pull/351) and [spatial_ifd.py](https://github.com/Chain-Frost/ryan-tools/blob/575409ad2a3f0be69ebdd052b54b8fd4aeec2480/ryan_library/functions/hydrology/spatial_ifd.py) | Exact public `Point`, `IFDSource`, `parse_ifd(raw,point,source)`, `IFDTable.depth(duration_min,aep_percent)`, `PointCache.get/store`, `collect_grids`. Cache identity is request params + snapshot, hash/time stored, no silent replacement, default offline. Project adapter calls actual parser rather than replicate it. User-attested receipt adds source/datum/version/lifecycle and required events; no transport or cache. |
| `spatial_ifd_catchments.py`, `spatial_ifd_rasters.py`, `generate_spatial_ifd.py` | Existing physical ellipsoidal weighting, exact registration, reference raster and output support, cache inspection/restart. Reuse; no GIS library or statewide raster implementation. |
| [#370](https://github.com/Chain-Frost/ryan-tools/pull/370), [work record](https://github.com/Chain-Frost/ryan-tools/blob/bfa41c8f1dd1b327f24f0757b159c4dd1ab6a7cc/docs/work/2026-12-01-wa-ifd-acquisition.md) | Draft 60 tile manifest (567,240 planned native cells), published guideline rainfall/temperature/loss reference tables only. No WA grid delivery, provider-approved pilot/bulk acquisition or authoritative ARR climate-loss boundaries. Consume bounded future cache products once schema/rights verified; no competing WA downloader, no speculative mosaic reader. |
| [#369](https://github.com/Chain-Frost/ryan-tools/issues/369) | Existing #351 acceptance 11,700 cell/event pairs, 11,608 exact; 92 residuals at 5 min; unresolved scalar datum/precision and rate limits. Do not repeat complete study or assert source equivalence. |
| `nested_storm_sources.py`, `nested_storms.py` (merged #350); `rainfall_loss_screening.py`, `rainfall_loss_workflow.py`, `arr_user_climate_losses.py` (integrated #332/#365) | Actual `read_arr_response(path)` constructs PyTUFLOW `ArrApiResponse` offline; `fetch_arr_response` explicit; `read_bom_source` delegates to PyRORB `read_bom_ifd_csv`. Existing response selection and source climate/IL/CL, ARF functions and screening. Preserve exact event/native basis and use maintained PyTUFLOW/PyRORB for conversions/model input. No new rainfall-excess/TP/ARF/CC calculations or engine. Installed PyTUFLOW/PyRORB not separately exercised here. |
| `ryan-scripts/hydrology-python/ARF-calcs.py`, `combine_ifds_v2.py` | Existing regional ARF coefficient/equations and 3-CSV combine/label lookup. Do not duplicate formulas/constants or combine tool; prefer existing PyTUFLOW ARF interface and maintained canonical BoM CSV reader for newly generated files. |
| Improvement-opportunities main, PR #5 | Main only initial package scaffold. PR #5 reviewed status/scope (Flavell 2000/2006 + RFFE handoff), no rainfall downloader. Keep PR #5 independent. #7 supplies catchment identity, #8 determines legacy Goldfields rainfall variables; neither dependency copied. |

Reviewed current official Data Hub [about](https://data.arr-software.org/about),
[limitations](https://data.arr-software.org/limitations),
[IFD guidance](https://data.arr-software.org/ifd_general),
[2026v1 changelog](https://data.arr-software.org/changelog),
BoM [IFD help](https://www.bom.gov.au/water/designRainfalls/revised-ifd/?content=help),
[FAQ](https://www.bom.gov.au/water/designRainfalls/ifd/ifd-faq.shtml),
[ARR87 technical help](https://www.bom.gov.au/water/designRainfalls/ifd-arr87/howtoIFDTool.shtml),
[AGCD averages](https://www.bom.gov.au/climate/maps/averages/rainfall/about.shtml)
and [PMP](https://www.bom.gov.au/water/designRainfalls/pmp/).
Source catalogue, source-key/units and consumer/adoption mapping, licence notes,
input contract and example: [tool documentation](../tools/rainfall-input-qualification.md).
No new rainfall requests, external communications, uploads or confidential data.

## Scoped delivery and verification

Deliver only confirmed gap: offline input qualification, explicit intake
receipts, exact event unit normalization/handoff and duplicate-adjustment
guard. Optional direct raw native BoM ARR response reader delegates to #351.
Ancillary datasets receive raw completeness/version/unit/identity/integrity
gate only; original readers and engineering checks remain mandatory.
No live endpoint, legacy archive automation, catchment geometry processing,
PMP, RORB, substantive hydrology equation, or generic universal framework.

| Check | Independent expected / tolerance | Actual |
| --- | --- | --- |
| Synthetic exact event and depth/intensity | 24 mm / 30 min = 48 mm/h; exact; no interpolation | Pass |
| BoM ARR87 worked public example | Bathurst Airport 6 min 100-year ARI 182 mm/h -> 18.2 mm, 1e-12 mm float allowance | Pass; source example not a site retrieval |
| Native retained BoM grid vs actual Ryan parser | NW native cells at 60 min 1%, 120 min 1%, 60 min 10% respectively 74.0, 94.1, 49.1 mm; exact match to stored decimal source precision | All 3 exact; 0 mm residual; not new provider certification |
| Actual parser malformed probes | Missing coordinates, missing exact table, wrong coordinates, malformed table must fail | All four rejected |
| Portable QA | Wrong units and basis/version, missing/wrong/duplicate events, nonfinite/nonpositive, stale/missing/tampered source, reference-only, missing/double dataset, duplicate ARF/CC, deterministic output/no-clobber, malformed provider version/object | Pass |
| Source provenance | Pinned original raw SHA plus original reference grid SHAs, no new downloads, explicit retrieval and CRS caveat; deterministic output | [Manifest](../../tests/fixtures/rainfall-inputs/reference-manifest.json) SHA-256 `5372735e4031496cafd385e05b4c1070af88cb925eefceb8f44b21a6d9a33ea3` |
| Native engine / GIS | Not in bounded scope; no source-wide WA/catchment performance or model acceptance claimed | Not run |

Reference details, exact replay command and rights: [fixtures README](../../tests/fixtures/rainfall-inputs/README.md).

### Local validation (Linux, 3 December 2026)

Python 3.12.16; Ruff 0.16.6; Pyright 1.1.414; pytest 9.2.0; build 1.6.1;
NumPy 2.3.5 for actual upstream reader only. Initial test collection failed
before editable install; strict typing flagged test doubles/kwargs; fixed and
re-ran. Commands from this checkout:

- `python -m pip install -e '.[dev]' --no-build-isolation --no-deps` (preinstalled dev tools).
- `python -m ruff format --check .` and `python -m ruff check .`: passed.
- `python -m pyright`: 0 errors, warnings or information messages.
- `python -m pytest`: 25 passed (24 scoped + 1 base); one unrelated preinstalled
  anyio plugin deprecation warning.
- `python -m build --no-isolation`: sdist and wheel built.
- `PYTHONPATH=../ryan:src python tests/fixtures/rainfall-inputs/replay_native_reference.py ../native-ref tests/fixtures/rainfall-inputs/reference-manifest.json`:
  actual source reader and original pin, 3 matching depths, 4 invalid responses rejected.
  Fixture directory created from git show of the pinned public blobs, never live provider calls.
- `git diff --check`: pass. Hosted Python 3.11 CI is separate and pending PR submission/maintainer action.

## Completion and blockers

- **Assigned development:** bounded offline review candidate ready.
  Catalogue and integration interface delivered; automated native point replay
  and generic normalized handoff validated. Not an automatically populated
  full catchment rainfall package.
- **Engineering acceptance:** pending. Source selection, location/datum,
  legacy method-specific rainfall/MAR period, actual ARR regions, loss type,
  pattern/ARF and climate adoption need owner review. No blanket source
  equivalence or validated live acquisition.
- **Remaining work:** #370 owner supply qualified and authorised WA raster
  and real region products/schema; #369 provider confirm datum/precision,
  supported request cadence and native sampling. Original reference fixture
  BoM timestamp unknown; never treat it as fresh data. Need authorised WA
  holdouts and independent field-level comparisons of ancillary products,
  including losses, preburst/TP ZIP, ARF coefficients and CC factors, before
  automatic ancillary release. Confirm MAR dataset period/aggregation and
  archival ARR87 extraction method via Issue #8 or engineer; manual until
  qualified. Do not repeat statewide work.
- **Review and promotion:** draft PR against main; host CI and owner engineering
  acceptance outstanding; no changes or promotion to Ryan Tools, no merge.
  Later consumer integration PRs use same receipt fields following review;
  no changes to PR #5. Next action Ryan/owner review this bounded candidate
  and confirm allowed provider data, then approve independently scoped
  follow-ups if needed.

## 3 December 2026 — ancillary qualification checkpoint (PR #13)

Follow-up authorised for the outstanding independent ancillary reference
checks. Continue on the existing draft #13 from head
`544293858cd2af7189c465045c3f9c30477db86e`, without changing its independent
base, shared interfaces or other worktrees. Current upstream main advanced
to `2df01c8a1a97341e50eb3283ca559bf3ada18cee` (merged register #2 only);
no overlapping paths. Checked changed-file lists for open PRs #3, #5, #11,
#12, #14 and #16: no overlap. PR #5 head remains `cf0d2c33d722a2b35d146565d16908239f6b4159`;
Ryan #370 remains draft at `bfa41c8f1dd1b327f24f0757b159c4dd1ab6a7cc`,
without approved acquisition or official region data. #369 unresolved.
Do not chase independent main changes or copy other PRs.

### Scope and evidence

Adds an optional exact-layer receipt/identity/shape gate through the actual
existing PyTUFLOW reader and a narrow exact event lookup for source QA.
No new source acquisition, interpolator, loss or climate algorithm, region
inference, dependencies, engine or statewide work. Unversioned responses
are explicitly reference-only. Operator-attested datum, layer release and
units still require independent evidence; equality of numeric values does
not establish source identity. Current recommended NSW products remain
separate from superseded ones and from native historical IFD. Reuse
[the pinned wheel and fixtures](../../tests/fixtures/rainfall-inputs/README.md#ancillary-replay);
earlier statements about lack of actual PyTUFLOW replay and no ancillary
field checks are superseded only for the following bounded reference evidence.

| Check | Independent expectation / acceptance | Actual |
| --- | --- | --- |
| Versioned NSW ARR 2026v1 public retained response | 60 min, 50/20/10/5/2/1% AEP: 6 displayed preburst ratios, 6 burst IL cells including explicit nonnumeric marker, 6 pattern IDs and ratios | All exact; no marker coercion or missing event substitution |
| Recommended preburst accessor | 88.3 mm (2030 point IFD) × 0.455 = 40.1765 mm, display 40.2 mm; ID 43252, 380 min / 5 min = 76 increments, sum 100%; independent normalization of original weights | All pass; arithmetic 1e-10 tolerance; explicit current basis, not a new combined-site package |
| ARF coefficients and region | ARR Book 2 v4.2 Table 2.4.2 East Coast North a–i, displayed region | 9/9 match exactly; unversioned baseline |
| Storm losses and region | Current published Northern Rivers 20 mm IL, six AEP-specific CLs / preburst percentiles, check 10% IL 20 / CL 2 against NSW official guidance; superseded IL 66 / CL 4.4 recorded separately | 6/6 rows and old pair exact; unversioned baseline; not WA |
| Design temporal patterns | Independently select original CSV rows; ten rare 60-min point and ten 720-min areal at illustrative 100 km²; IDs, region, step, all increments, duration closure and sum within published rounding | 20/20 patterns pass; separate regional CSV fixtures, not site data |
| Climate accessor | SSP2-4.5 2050, 10 historical-baseline rainfall factors and separate IL/CL factors equal published display | 12/12 match; diagnostic only: climate extract has no location, provider release or retrieval date |
| Raw and repeatability | Verify five original SHA-256 values, pinned reader version, deterministic comparison evidence | Two byte-identical ancillary replays; [evidence](../../tests/fixtures/rainfall-inputs/ancillary-reference.json) SHA-256 `c27886aea28d746e9acb6b91123d21758cbee7cf186c70e1cb06b3c39904e9f3`; native replay remains byte-identical |

Sources: public example display (previously documented coordinates only,
access-time label 3 December 2026 03:03AM, zone unspecified), ARR Book 2
v4.2 Table 2.4.2, original retained versioned NSW JSON at the public test-data
pin, and separate unversioned PyTUFLOW cache extracts at Ryan Tools main.
Full URLs, source capture and receipt dates, hashes, assumed CRS, source
licence and precision rationale in fixture README and report. No new
provider capture or confidential data sent, no extra raw provider files
redistributed. The climate diagnostic shows a reader capability, not
location/version parity. The recommended preburst numeric comparison uses
the separate public display depth as an explicit input; the script does not
claim a fresh site package.

### Actual validation

Linux Python 3.12.16, same Ruff 0.16.6, Pyright 1.1.414, pytest 9.2.0,
build 1.6.1; PyTUFLOW 1.3.1 exact wheel SHA in fixture README. In an isolated
local validation import path (dev tools and required upstream import
dependencies, no repository dependency edits), ran from repo root:
- `python -m ruff format --check .`, `python -m ruff check .`: pass
  (initial ambiguous multiplication-sign comment corrected).
- `python -m pyright`: zero errors/warnings/information.
- `python -m pytest`: **46 passed**, 21 new + 24 earlier scoped + baseline;
  one preinstalled anyio plugin deprecation warning. No skipped tests.
- `python -m build --no-isolation`: sdist and wheel built successfully.
- `PYTHONPATH=../validation-deps:../ryan:src python tests/fixtures/rainfall-inputs/replay_ancillary_reference.py ../public-arr-full.json ../ryan/tests/functions/hydrology/fixtures/arr_cached <new-output.json>`:
  actual pinned wheel, no native model. Two independent runs byte-identical;
  input `public-arr-full.json` is exact original retained results(2).json.
- `PYTHONPATH=../validation-deps:../ryan:src python tests/fixtures/rainfall-inputs/replay_native_reference.py ../native-ref <new-output.json>`:
  all three exact depth comparisons and four malformed response rejections;
  output equals earlier manifest. `git diff --check`: pass.

**Acceptance status:** bounded ancillary API and reference evidence ready for
Ryan's review; still no production project package. Unversioned losses and
region data cannot be promoted from reference to verified site status; get
authorised versioned WA captures for applicable region, validated TP ZIPs,
climate factors and independent holdouts. #370 WA data delivery, #369
provider questions, MAR climatology/aggregation and historical ARR87
archive/legacy regional method inputs remain external gates. Engineering
adoption of losses, preburst, ARF, climate and regional source selection,
and hosted CI/owner approval, all still outstanding. Keep PR #13 draft and
issue #9 open; no merge, promotion or changes to PR #5.

## 3 December 2026 — legacy ARR87 and MAR checkpoint (PR #13)

Continue within assigned #9 and existing PR #13 from
`3b5fcac8eca917906296f750893f25775cd19fe4` (previous exact-head hosted CI
passed, run 47049193760). Independent main `2df01c8a1a97341e50eb3283ca559bf3ada18cee`;
reviewed open #3/#5/#11/#12/#14/#16, no owned path overlap. PR #5 remains
`cf0d2c33d722a2b35d146565d16908239f6b4159`. Ryan main still
`575409ad2a3f0be69ebdd052b54b8fd4aeec2480`; #370 still draft,
`bfa41c8f1dd1b327f24f0757b159c4dd1ab6a7cc`; #369 access/datum questions
unresolved. No shared files, method PRs or statewide code edited.

### Source and reuse decisions

- BoM non-Flash CDIRSWebBasic form reachable, requires conditions and
  coordinate-caveat acknowledgement, linked caveat inaccessible in this
  environment. No submission or new data request; native response, datum
  and access terms remain unverified. Official help describes exact nearest
  0.025° grid identity, standard ARIs and coefficient formula. No same API
  found in reviewed Ryan/PyTUFLOW source; deliberately small published
  polynomial evaluation, not regeneration of ARR87 curves or flow
  equations. Raw master chart values are six 2/50-year ARI × 1/12/72 h
  intensities, plus skew and F2/F50, never modern IFD substitutes. Confirm
  original method-specific parameters with Issue #8.
- BoM AGCD annual climatological product (1991–2020) and older documented
  climatology periods; separate supply/redistribution restrictions in
  source metadata. No authorised original annual grid obtained. Public
  BoM station 012046 display reviewed; CSV link returned inaccessible,
  station data are reference-only, not parsed original CSV. Display gave
  236.4 mm annual mean, 116 equivalent years (not complete years) and
  available record 1898–2020. Other cached displays can differ. Do not use as
  WA catchment MAR. SILO documented national monthly NetCDF path is a
  prospective approved alternative, not equivalent source or downloaded
  data; record complete calendar-year totals, then mean; do not copy
  monthly-mean/upper-bound error from illustrative example.
- Reviewed actual Ryan `spatial_ifd_rasters.read_reference_raster`,
  `spatial_ifd_catchments.read_catchment_polygon` and `catchment_weights`.
  Reuse for one bounded self-contained, unpacked local annual-mean GeoTIFF
  and named GPKG layer (10,000-cell limit, strict coverage); NumPy weighted
  mean of annual raster values, no IFD or separate GIS algorithm. Source
  extraction and clipping with established tools, original raw hashes,
  source period, units, transformation and geometry evidence retained
  separately. Preserve all explicit restrictions (including positive
  pixels of upstream IFD raster reader). No licence assumption or new
  cataloguing of statewide rasters.

### Behaviour and independent evidence

| Check | Expected and actual |
| --- | --- |
| ARR87 Bathurst published 6 min 100-year evaluation | Printed 181.908588514 mm/h, 182 rounded; actual 181.908588514, half final printed digit tolerance. Normalized depth retained; no datum or live claim. |
| Legacy handoff | Same point datum and unambiguous nearest 0.025° node; original source receipts, exact standard ARIs, positive finite intensity, exact six master values; missing/wrong/duplicate inputs and out-of-range durations fail. |
| MAR station input | Source Annual = 236.4 mm/year, rounded monthly sum 236.5; exact station, period and source semantics, short-record warning, invalid units/value/year/data/hash reject. Reference-only. |
| Real pinned Ryan GIS reader with synthetic local annual-mean raster | Analytic 2:1 weights across same-latitude fractional cells, mean (2×100+400)/3 = 200 mm/year; actual 200.000000000. Full area closure; five invalid source cases (NoData intersection, uncovered extent, wrong CRS, packed scale, wrong embedded unit) rejected. Source NoData outside polygon not included. |
| Provenance | [Transcribed reference facts](../../tests/fixtures/rainfall-inputs/legacy-climatology-reference.json) SHA-256 `cc85249cca65dfaba3afe6c856ef470c341a4585ffac5a6f7bf646a795cfd0ca`; original provider binaries not claimed. Temporary generated raster and geometry hashed per run. No project data. |

Source URLs, exact access and permitted local handoff, output contracts,
licence/provenance and remaining limits documented in [usage](../tools/rainfall-input-qualification.md#historical-rainfall-and-mean-annual-rainfall-follow-up)
and [fixture replay](../../tests/fixtures/rainfall-inputs/README.md#legacy-and-mar-replay).
The earlier catalogue statements about no MAR intake or legacy coefficient
evaluation are superseded only by this bounded offline functionality.

### Validation

Linux Python 3.12.16, Ruff 0.16.6, Pyright 1.1.414, pytest 9.2.0,
build 1.6.1. Actual local GIS reader dependencies: Rasterio 1.5.2,
Fiona 1.10.1, NumPy 2.5.5, Shapely 2.2.0, PyProj 3.8.0. These are
local optional validation dependencies, not added to the portable package.
Initial strict typing and lint failures corrected and rerun without weakening
the assertions. From project root with `PYTHONPATH=../validation-deps:../ryan:src`:
`python -m ruff format --check .`, `python -m ruff check .`,
`python -m pyright` (0 errors/warnings/information), `python -m pytest`
(**60 passed**, 14 additional, one preinstalled AnyIO deprecation warning),
`python -m build --no-isolation` (sdist and wheel) passed.
`python tests/fixtures/rainfall-inputs/replay_legacy_climatology.py`
passed all source and GIS comparisons above. No native TUFLOW/RORB or
real WA GIS acceptance claimed.

**Completion:** saved MAR and ARR1987 input/QA contracts plus independent
published example and actual synthetic GIS replay ready for Ryan review.
No production acquisition/acceptance of these legacy or climatology data.
Remaining: (1) approved original source/datum/format/terms and versioned
WA grids/region products, (2) method-specific legacy MAR period and ARR87
raw inputs, (3) authorised independent real WA holdouts, including
location/version-qualified ancillary layers, (4) owner approval.
Keep #9 open and #13 draft. Do not merge, promote or modify unrelated PRs.

## 3 December 2026 — BoM point CSV and Perth holdout checkpoint (PR #13)

Continue from draft head `4a3531d274e307a324c89441a1f20dd1bd4310e2`
(hosted Windows Python 3.11 run 47051432426 passed). Main remained
`2df01c8a1a97341e50eb3283ca559bf3ada18cee`; reviewed other open PRs
#3/#5/#11/#12/#14/#16, no path overlap. #5 remained at
`cf0d2c33d722a2b35d146565d16908239f6b4159`. #370 still draft plan at
`bfa41c8f1dd1b327f24f0757b159c4dd1ab6a7cc`; #369 awaits provider response
or scheduled review (12 December). Do not make further acquisition requests,
retry or bypass restrictions ahead of approved bounded plan. No new service
data request or confidential data transmitted; only already indexed public
BoM display references reviewed. Changes only within assigned rainfall
input source, tests, fixtures, usage and work record.

Reviewed actual [PyRORB parser](https://github.com/Chain-Frost/pyrorb/blob/a7fccacf1b964a598680803f47dcac208789b1bf/src/pyrorb/bom_ifd.py)
(Sustainable Use License) and Ryan `nested_storm_sources.read_bom_source`
delegation to the same reader. Existing [original Margaret River evidence](https://github.com/Chain-Frost/ryan-tools/blob/575409ad2a3f0be69ebdd052b54b8fd4aeec2480/docs/work/2026-11-28-nested-frequency-storms.md#29-november-2026--original-bom-export-acceptance-and-main-reconciliation):
original owner-supplied November 11 IFD and all-design BoM CSVs, 29 durations
× 7/18 labels, 203 common cells equal, original SHA-256 values recorded
there. The original private data are not available in this checkout and are
not necessary for this public reference replay. No original files accessed
or redistributed. PyRORB remains the reader owner. No copied code, new
dependency, new CSV grammar, interpolation, or winter factor calculation.

Added `bom_point.read_bom_point_csv`: verify receipt bytes; invoke actual
PyRORB parser; validate native IFD/all-design title and unit, exact expected
source issue date, unique mandatory metadata records, request and actual
nearest half-offset 0.025° cell echoes. Provider-reported cell determines
tie identity; no general tie rule inferred. Retain requested position
separately from sampled cell. Reject ARI, absent event, inconsistent
coordinates/units, duplicate normalized events, stale receipt and
unqualified datum in normal mode; preserve exact EY vs AEP and exact
one-in-N percentages, original probability labels aligned to caller's
event order. Structured manifest is exclusive-create, reproducible and
includes issue date and both coordinates. CSV cannot prove datum,
unmodified annual basis or acquisition date; operator must verify these.
Raw and normalized values are not design approval.

### Independent WA reference evidence

Three already indexed public BoM pages give two adjacent Perth grid-cell
centres and separate EY tables. Use **transcribed public display facts**
only, no native exports or fresh retrieval timestamp. See
[fixture provenance and replay](../../tests/fixtures/rainfall-inputs/README.md#perth-point-display-replay).
All runs flagged reference-only, unknown source datum, original dates
unverified; displayed issue dates known. Three pages are not a single
source snapshot.

| Source | Sampling/result |
| --- | --- |
| Perth north, issued 31 October 2026 | Request 31°57′00″S, 115°51′46″E; centre (-31.9375, 115.8625); 24 h/1% AEP 139 mm. |
| Perth south, issued 24 November 2026 | Request 31°57′02″S, same longitude; centre (-31.9625, 115.8625); 24 h/1% AEP 138 mm. |
| Perth south EY, issued 20 November 2026 | Same south centre, 24 h 0.5/0.2 EY = 62.1/74.4 mm; south IFD 50/20% AEP = 56.0/72.9 mm. Different native event definitions; no substitution. |
| Actual PyRORB parser | Six generated, labelled derived CSVs, 66 values in 33 paired events, all exact source-decimal value and label comparisons pass. Original source display rounding intervals overlap for every pair; max residual 0.384 mm, max rounding-budget fraction 0.705882. Eight 1% independent coefficient calculations using BoM's published log-depth equation and coefficient/display rounding intervals all pass. |

Native source provenance and minimum data requirements for future original
capture are documented in [usage](../tools/rainfall-input-qualification.md#native-bom2016-point-csv-handoff-follow-up).
This is point-value/metadata normalization evidence only; not WA grid
coverage, real catchment input, source retrieval or current ARR parity.

### Verification

Linux Python 3.12.16, Ruff 0.16.6, Pyright 1.1.414, pytest 9.2.0,
build 1.6.1. With `PYTHONPATH=../validation-deps:../pyrorb-ref/src:../ryan:src`
and actual PyRORB commit above, local `python -m ruff format --check .`,
`python -m ruff check .`, `python -m pyright` (0/0/0),
`python -m pytest` (**76 passed**, 16 additional),
`python -m build --no-isolation` (sdist/wheel),
`python tests/fixtures/rainfall-inputs/replay_perth_bom_point.py`
all passed. From the pinned PyRORB checkout,
`PYTHONPATH=../validation-deps:src python -m pytest tests/test_bom_ifd.py -q`
**41 passed** (existing upstream tests). Initial test expectation on
requested event ordering and lint/typing mistakes were corrected; no
reference assertion weakened. Both suites emitted the preinstalled
AnyIO pytest deprecation warning. No native solver or private WA file
replay performed.

**Completion:** bounded offline point CSV integration and real WA public
reference comparisons ready for Ryan's review; not yet production
acquisition. Outstanding: approved provider conventions/datum/terms,
native WA grid and region products, authorised original WA point/catchment
holdout files and location-qualified ancillary data, method-specific
ARR87 master inputs and suitable MAR reference period/source, and Ryan's
acceptance. Keep #9 open, #13 draft, #5 untouched. Do not merge or promote.

## 3 December 2026 — bounded native catchment grid handoff (PR #13)

Resume from exact draft head `54a9a08cb10e3ad6424380d85d73ad8f18626731`
(hosted Windows Python 3.11 run 47053508066 passed). Main unchanged
`2df01c8a1a97341e50eb3283ca559bf3ada18cee`; inspected other open PRs
#3/#5/#11/#12/#14/#16/#19/#20 and their actual changed paths. None overlaps
the owned rainfall-input paths. #5 remains at
`cf0d2c33d722a2b35d146565d16908239f6b4159`. Keep independent draft #13,
no shared config, upstream or competing task edits.

Ryan #370 is now draft head `29e526f6e133885ebead8ced5420b65ff167ac6a`:
validated ABS GDA94 boundary and 60 planned tiles, but BoM portal returned
HTTP 403 before extent submission, 2026-12-03 13:04:55 UTC. No WA rainfall
downloads. #369 [checkpoint](https://github.com/Chain-Frost/ryan-tools/issues/369#issuecomment-7379395982)
keeps datum, raw rounding, sampling, region and provider approval open.
Do not repeat requests or bypass restrictions; WA-wide formats and
official ARR region geometry remain upstream gates. Read Ryan Tools actual
main `575409ad2a3f0be69ebdd052b54b8fd4aeec2480` and its
`spatial_ifd_rasters.read_reference_raster`,
`spatial_ifd_catchments.read_catchment_polygon/catchment_weights`,
`CatchmentWeights.mean_depth`, `SpatialIFDGrid` and native tests.
The existing reader handles native depth raster interpretation and the
existing weight calculation handles full polygon intersections and
ellipsoidal area closure. Ryan Tools SUL: invoke approved installation,
no source copied or runtime requirement added. The native catchment
handoff is the small missing consumer contract, not a statewide
collector, mosaic builder, replacement GIS or rainfall processing method.

Added `bom_grid.read_bom_catchment_grids` on one retained original
native extent with exact events. Based on official
[BoM grid filename/units and event catalogue](https://www.bom.gov.au/water/designRainfalls/revised-ifd/?content=help),
support 29 standard durations and ten exact annual AEP columns;
deliberately exclude rounded EY/ARI aliases. Original known projection
member hash required, actual GDA94 0.025° half-offset grid registration,
exact common grid, original event member name, units and NoData, single
full closed named polygon feature and exact geometry hash. Consider a
different projection/format or mixed/partial tile set unqualified; no
guessing or relabelling. Record the reviewed capture ID, compatible
receipt dates/provenance and raw/geometry/projection hashes; verify again
after reading. Same dates or correct filenames are not proof of capture
authenticity. Missing/extra/duplicate event, mixed capture metadata,
stale or wrong source, wrong datum/grid, altered source, auxiliary files
and incomplete coverage fail; NoData outside weighted polygon allowed.
Reference-only for unknown retrieval date. Output is area-weighted mean
of native **point rainfall depths**, not true areal IFD, climate-adjusted,
ARF-adjusted, winter factored or adopted design rainfall.

### Independent actual source and geometry replay

Pinned test-data `b7fca6986abb870564452c6ed8f886461e2e8a10`, original
public BoM ASCII bytes, original projection and original service-returned
GDA94 Geofabric V3.3 HydroID 26775986 (not WA and not project geometry).
Hash-checked Ryan upstream independent Albers summary, original source
member inventory. Three selected means and full 250 distinct common
annual-AEP event files compared against the independent upstream mean
column (25 durations x ten AEPs); 250/250 within the preregistered Ryan
1e-6 relative numerical criterion; max absolute error 1.38111317938e-7 mm.
No new BoM/ARR parity tolerance or live access. No fabricated acquisition
date; source received December 1, exact original acquisition unknown.

| Event | Actual catchment mean point depth (mm) | Independent mean (mm) |
|---|---:|---:|
| 60 min / 1% | 74.305573397975 | 74.305573399765 |
| 120 min / 1% | 94.308098332596 | 94.308098334893 |
| 60 min / 10% | 48.886710913898 | 48.886710915212 |

Five positive-weight cells; whole/covered catchment areas
7,167,168.173389 / 7,167,168.172926 m², independent whole
7,167,168.17373 m². Three-event derived manifest SHA-256
`7029fa3f90bb2f7d2c5e0fe3b48278ea9e8b5467f57b300c855392b309485dca`;
two local executions byte-identical. Physical synthetic rectangle covers
one full west native cell and half east, same latitude band; independent
2:1 area ratio gives 40/80 mm, 40/40 mm/h. Actual reader ignores southern
zero-weight NoData and rejects five rehashed invalid input variants:
intersected NoData, mismatched native registration, off-grid centre,
wrong spacing, incomplete polygon coverage. No confidential data.

### Validation

Linux Python 3.12.16, pytest 9.2.0, Ruff 0.16.6, Pyright 1.1.414,
build 1.6.1. Optional native GIS environment: NumPy 2.5.5, Rasterio 1.5.2,
Fiona 1.10.1, Shapely 2.2.0, PyProj 3.8.0. From checkout with
`PYTHONPATH=../validation-deps:src`: Ruff format check/lint, strict Pyright
(0 errors/warnings), all **93 portable tests** (17 new, none skipped),
sdist and wheel build passed. In actual optional upstream environment
`PYTHONPATH=../validation-deps:../ryan:src PROJ_NETWORK=OFF`, run
`python tests/fixtures/rainfall-inputs/replay_bom_catchment_grids.py <fixture-root> <new-output.json> <pinned-upstream-summary.csv>`,
pass including 250 comparisons and all defect probes. Corrected one lint
comment finding and reran complete checks; preinstalled AnyIO plugin emitted
a deprecation warning. No new native RORB/TUFLOW modelling, provider
queries, live or original WA catchment intake performed.

[Usage](../tools/rainfall-input-qualification.md#native-bom2016-catchment-mean-point-depths-offline-grid-handoff)
and [reference replay](../../tests/fixtures/rainfall-inputs/README.md#native-catchment-grid-replay)
record precise source/licence, limitations and interface. No shared
schema change. Ready for bounded review, not production acceptance.
Remaining actual WA acquisition/provider datum/permission/regions and
method-specific legacy/MAR and ancillary adoption, private authorised
catchment review and Ryan's approval. Keep #9 open and #13 draft; no
modification to #5, no merge or promotion.


## 9 December 2026 — Datapack ownership and continuous historical duration

Assigned continuation #9, existing draft #13 from `90ad1ef21e92f573b306e6705ad322050a8917ce`.
Current main `e7e89b5bc38e181a85d8519cde0bc4b69e3d3ee5`; compared original
base to main, only shared register/instructions changes. Other open PRs
#3/#5/#11/#12/#14/#16/#19/#20/#23 checked for rainfall path overlap: none.
Reviewed AGENTS, development guide, register and active links IMP-037/039/053.
No shared config, register, other PR or upstream code edits.

Ryan main `922927a26bad1272d7a008109c289f2b6e471f2f`; #370 merged
`3090d040f2a4c10159080039d49069bb7ebb6c1a`, acquisition handoff only.
Datapack old name resolves to canonical Chain-Frost/hydrology-datapack
(ID 1475251203), main `9a2e2f976f5a9971ed9b9e4b436dcee3e48de5c6`.
Reviewed #17/#18/#19/#20/#21, #23 head `954d9d64f41c228d4415be10f28c36f1b1eeefd4`,
#22 head `555b31aabe1865c8079ca67203f3abc517e5a5e6` and v1.2 release
metadata; Toolkit #84 `560f6985f047b63908c80629b0881c3047e2d84e` actual
registry API and transport scope. Ryan #394 is exact WA NetCDF project
consumer owner, not a gap to implement here. Ryan #393 covers nested batch
RecIFD; #390 `d57500b2b242c691bf1ead6feab9b89c7e109ab0` BoM screening
candidate; PyRORB #409 `01c3806ea048a1440c97c3ff206911ef075e853d` merged
prepared-reference reader. #369 remains open. #22/PR #23
`29ab9aa503e7d7f484bd2cf317ca05946345ef85` actual runbook and source
catalogue confirm PRM exact fractional tc gap, IFM historical MAR and
method-specific ARI limits. Reuse existing curve evaluator and receipt
gate; no competing provider/reader, ARF/CC algorithm or regional method.

See [updated availability register and usage](../tools/rainfall-input-qualification.md#9-december-2026--datapack-distribution-and-project-intake-supersedes-acquisition-status-above).
Current v1.2 published native WA IFD, earlier 403 is historical. Release
asset metadata verified; direct inventory connector request returned 404,
local clone DNS failed. Actual payload, inventory contents, local WA
extraction, donor/production parity and independent regional acceptance
not run here. Other dataset statuses are deliberately not inferred.

Continuous historical curve API reuses the existing polynomial, preserving
modern Event integer-duration validation. Added receipt-bound result,
exact hours and ARI, original and sampled point, tc derivation, normalized
depth/intensity, explicit no ARF/CC, exclusive-create evidence and duplicate
event checks. No original WA historical archive data retrieved.
Independent numerical oracle on local Python 3.13.5: 50-digit Decimal
direct powers of ln(hours) and exponential using the published Bathurst
coefficients (not Horner). Expected 0.125 h = 165.34365487386698456 mm/h,
20.66795685923337307 mm; 1.234567 h = 44.98670378010108013 mm/h,
55.53909992568805019 mm; 72 h = 2.32959256825412922 mm/h. The prior
published 0.1 h example gives 181.908588514 mm/h. Arithmetic tolerance
1e-12 relative (published example half final digit); not hydrological
precision. Tests cover exact duration/ARI, previous integer contract,
provenance, stale/unqualified/hash rejection, manifest and boundaries.
Local repository clone unavailable, Ruff/Pyright/build unavailable in
this environment; exact-head hosted CI required, no new suite pass
claimed before results. Prior 93 tests/native reference evidence are
historical. No source acquisition, client information, external project
submissions, merge or promotion. #9 stays open; #13 draft; Ryan approval
and real authorised local comparison remain necessary.

## 9 December — PR #29 integration compatibility and MAR identity guard

User directs actual child-to-parent delivery after component verification
and owner approval. Integration PR #29 held draft head
`418f2b9d77101a85699d3d589940c571430de741`, branch
`feat/issue-24-regional-hydrology-integration`, main
`e7e89b5bc38e181a85d8519cde0bc4b69e3d3ee5`. Original #13 closed/unmerged,
fork branch preserved at `48d4884c5c875fa0e8f4cb8a8ae2867bba3e6d47`.
Attempted reopen of original draft under continuation scope; GitHub HTTP
422 "state cannot be changed. The repository may be missing relevant data."
Direct cross-repo compare returned 404; local git DNS failed. No replacement
PR, force push, retarget or merge attempted. Need owner/GitHub support to
recover original PR linkage; do not copy the implementation to parent.

Compared actual Git tree blob paths against original common baseline:
28 rainfall changed paths, nine parent changes including main register
updates, zero overlap. No rainfall files currently present in parent.
Checked changed paths of open #3/#5/#16/#19/#20/#23/#27/#28: no overlap.
This is a path-level assessment, not a proven Git merge or combined test.
Read #5 methods/workflow at cf0d2c33, #14 runbook at 18bba23f,
#23 screening at 6ff96efd, #29 work record and existing rainfall modules.
#5 rainfall is supplementary sample evidence, not regression driver;
#23 historical MAR / exact tc and native ARI remain separate. #14's
multi-site polygon layer must be selected per ID. Confirmed Ryan Tools main
922927a2 `spatial_ifd_catchments.read_catchment_polygon` intentionally unions
all features. Existing native IFD checks one feature; MAR lacked that
check. Added a bounded guard before reading the raster, with four portable
regressions for zero/two features, wrong driver, and single-feature
forward path. No new GIS algorithm, dependency, shared schema, upstream or
other PR changes. See the integration handoff in the usage document.

Independent native helper replay, Linux Python 3.13.5/Fiona 1.10.1:
three synthetic GeoPackage layers containing 0, 1, 2 distinct polygon
features respectively rejected, accepted, rejected. This exercises the
exact added helper only, not full MAR raster/receipt pipeline. Independently
recomputed previous published Bathurst reference using Decimal precision
50 direct powers: 0.1 h 181.90858851380407 mm/h, 0.125 h
165.34365487386698 mm/h, 1.234567 h 44.98670378010108 mm/h, 72 h
2.329592568254129 mm/h; agree with existing test values. Full committed
pytest/Ruff/Pyright/build and exact-head hosted CI not run; no local
clone available, dev tools absent, original PR recovery blocked.
#394 still open/unassigned with no matching implementation PR on Ryan
main. Actual WA dataset and project extraction, historical data and
engineering review remain held. No confidential data or new acquisition.
Issue #9 remains open. Coordinate #29 and #14; retarget original only
after recovery, exact-head full validation and owner-agreed readiness.
