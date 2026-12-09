# Project rainfall input qualification (IMP-037)

**Incubation only.** For a particular catchment or authorised public reference location,
consume already acquired files from existing tools; validate the exact event, rainfall
basis and provenance before later engineering calculations. This is not a downloader,
rainfall-loss model, spatial processing implementation, ARF/CC calculator or PMP estimator.

## Project input contract

Before retrieval, establish method and edition, jurisdiction, catchment ID/boundary
and area (km²), centroid and outlet, actual representative location when different,
geographic CRS and coordinate transformation, requested event labels and durations,
point vs spatial-mean vs ARF-reduced rainfall, source release and climate scenario.
A catchment area or geometry digest must come from the delineation workflow; do not
derive it from the IFD request. Keep a project-local immutable snapshot of raw
response(s), provider metadata, selection/warnings, licences, and the normalized
manifest. Never submit client coordinates, polygons, project name, paths or reports
to a public service without explicit data governance approval. Never commit those
items (including a manifest with coordinates) to this public repository.

## Data catalogue and consumer mapping

Source review: 3 December 2026. The following describes documented availability,
not live service parity. **Automatic** means a documented existing source/tool path
exists, subject to permissions and cache availability. The adapter directly reads
the verified ARR native BoM point table and selected ancillary ARR layers through
existing upstream readers; other rows are handoffs or engineering inputs. Do not silently use a nearby result or zero for gaps.

| Input / normalized units and identity | Automated source and existing interface | Limitations / downstream input decision |
| --- | --- | --- |
| Native BoM 2016 point IFD, depth mm / intensity mm/h, duration min, exact AEP %, original EY label | [BoM 2016 system](https://www.bom.gov.au/water/designRainfalls/revised-ifd/?year=2016), [export help](https://www.bom.gov.au/water/designRainfalls/revised-ifd/?content=help); ARR `AllIFDDatasets/BoM IFD Depths` via Ryan #351 `parse_ifd`. For BoM point CSV reuse `pyrorb.bom_ifd.read_bom_ifd_csv` via Ryan `nested_storm_sources.read_bom_source`. | Select native 1961–1990 nominal baseline; source period up to 2012. BoM system 29 standard durations 1–10,080 min, standard probabilities 12 EY to 0.05% AEP; ARR native table in reference has 25 durations (5–10,080 min) and 13 AEP columns only. Not full BoM event inventory. Preserve requested and sampled locations, actual GDA94 raster registration, units; sampled point datum unresolved (#369). |
| Catchment spatial average of point IFD depth (mm), same event and climate basis | `spatial_ifd.collect_grids`, `spatial_ifd_rasters.read_reference_raster`, `spatial_ifd_catchments.catchment_weights`, `CatchmentWeights.mean_depth` | Prefer qualified native local rasters once available (#370). Exact grid registration, polygon CRS, fractional-area weighting, total area closure and full NoData coverage required. Mean point depth is not ARF-adjusted areal design rainfall. |
| Current/default or alternative IFD | [ARR IFD guidance](https://data.arr-software.org/ifd_general), `BoMIFD` (default/frequently `RecIFD` in response), `AllIFDDatasets`, `CCAdjIFDDatasets`; PyTUFLOW `ArrApiResponse.ifd_table(year)`; saved JSON via Ryan `nested_storm_sources.read_arr_response` | ARR 2026v1 defaults 2030; jurisdiction may choose envelope, historical/native/current available as described in [changelog](https://data.arr-software.org/changelog). Specify product, exact table, period, SSP, jurisdiction and if adjustment applied; do not feed to legacy regional formula. Direct parser not qualified here. |
| Mean annual rainfall, mm/year | BoM [AGCD rainfall averages](https://www.bom.gov.au/climate/maps/averages/rainfall/about.shtml), [metadata](https://www.bom.gov.au/climate/maps/averages/rainfall/metadata.shtml), [gridded climate dataset availability](https://www.bom.gov.au/climate/averages/climatology/gridded-data-info/gridded_datasets_summary.shtml); climate station statistics as alternate | No MAR option in documented ARR Data Hub API. 1991–2020 climatological grid, not legacy calibration MAR necessarily. Use separately approved station climatology or native grid, record averaging period, station record/coverage or polygon intersections and CRS. Station point is not catchment average; historical source/period adopted by regional method must be established. Bounded annual-mean raster intake and station handoff now provided below; no MAR acquisition or independent GIS algorithm. |
| Legacy ARR1987 design rainfall intensity (mm/h), ARI years, minutes | [BoM ARR87 archive tool](https://www.bom.gov.au/water/designRainfalls/ifd-arr87/), [technical help](https://www.bom.gov.au/water/designRainfalls/ifd-arr87/howtoIFDTool.shtml) | Original 13 standard durations 5 min–72 h, 7 frequencies 1–100 year ARI; nearest 0.025° node. Manual archival export/check while tool available; no verified automated endpoint or parser. Keep raw chart inputs (six master values, regional skew and short-duration factors) and polynomial coefficients where demanded by legacy equations, separately from current IFD. Saved standard-ARI coefficients and raw master-parameter intake described below; no ARI-to-AEP conversion. |
| Initial storm/burst loss (mm), continuing loss (mm/h) | `NewStormLosses` or jurisdiction-specific `StormLosses`, `CCAdjLosses`; `pytuflow.arr.api_client.ArrApiResponse.layer` and Ryan `rainfall_loss_workflow`, `rainfall_loss_screening`, `arr_user_climate_losses` | Capture storm versus burst definition, preburst already accounted for or not, provider/jurisdiction flags, grid/catchment aggregation and climate loss reference year; engineer decides loss method and adopted IL/CL by catchment/soil, calibration and local guidance. No assumption that regional losses are calibrated local losses. |
| Temporal patterns | `TemporalPatterns`, `ArealTemporalPatterns`; saved point/areal TP CSVs/ZIPs via PyTUFLOW and existing screening workflow | Region IDs, pattern event ID, duration min, AEP band, timestep min, sequence increments (% or fraction), point/areal area class and all required ensemble members. Preserve original payload/ZIP and extracted files; check increments sum to 100% or 1, coverage and timestep/duration closure through existing engine. Missing areal patterns are not a point substitute. |
| Preburst | `Preburst`, `OtherPreburst`, jurisdiction-dependent `RecPreburstTP`; existing ARR response and loss/storm workflow | Depth mm or dimensionless ratio, percentile, duration/AEP, pattern ID and source baseline. 2026v1 default uses 2030 IFD-derived preburst; do not subtract preburst twice or mix ratio/depth or baselines. Engineer selects burst vs complete storm and percentile. |
| ARF inputs | `ARFParams` exact region and coefficients a–i, [ARR Book 2](https://arr.ga.gov.au/arr-guideline); Ryan `nested_storm_sources.arf_for_curve` delegating to `pytuflow.arr.arf.arf_factors`; historical `ARF-calcs.py` | Need catchment area km², duration min, annual probability, region and applicability, min/frequent-event policies. Dimensionless ARF, not rainfall itself. Check frequent-event rules, duration below 30 min, area/duration range, zero/unity fallback; no new equation in this PR. |
| Climate change | `ClimateChange`, `CCAdjIFDDatasets`, `CCAdjLosses`; PyTUFLOW `climate_change_rainfall_factors(year, ssp)` and `climate_change_loss_factors(year, ssp)`; #370 published [ARR Book 1 v4.2](https://www.arr-software.org/pdfs/ARR_190514_Book1_V4.2.pdf) Ch 6 rate tables | Record baseline period, target year/time window, SSP or GWL, ΔT °C, duration-dependent rainfall multiplier, separate IL and CL multipliers (dimensionless), region/version and uncertainty separately. Engineer selects scenario/service life; do not apply absolute historical uplift to already 2030-adjusted IFD. Guideline rates (%/°C) are not provider-matched factors. |
| Relevant regions | `RiverRegion`, TP/areal-TP region and loss/ARF identifiers in response, jurisdiction notes; [Data Hub limitations](https://data.arr-software.org/limitations) | Distinct region classifications, never use one as proxy for another. Point boundary ties and greatest-intersection/representative-point rules apply; polygon losses use fractional grid averaging; optional outlet selects jurisdiction for some layers. ARR-adjusted climate loss regions are not generic NRM regions. Official polygons or provider grid required for offline classification (#370/#369). |
| RORB routing and PMP | ARR rainfall/loss data as above; [BoM PMP methods](https://www.bom.gov.au/water/designRainfalls/pmp/) | RORB catchment network, kc, m, calibration, spatial and temporal pattern selections and runoff routing remain engineering inputs. PMP requires approved applicable GSDM/GTSMR/GSAM method, catchment area/shape, terrain, moisture and applicable storm-region datasets; not extrapolated from rare IFD/AEP. No PMP calculation/acquisition here. |

### Why ARR1987 must be separate

[BoM IFD FAQ](https://www.bom.gov.au/water/designRainfalls/ifd/ifd-faq.shtml)
compares ARR87 (~1983 data cutoff, Log-Pearson III) with BoM 2016 (2012 cutoff,
GEV L-moments). In particular it states that Probabilistic Rational Method
calibration used ARR87, not 2016 IFD. 50% modern AEP is not 2-year ARI; the
modern table has approximately 39.35% at 2-year ARI frequency semantics but
this does **not** turn a modern quantile into the historical quantile. Keep
legacy rainfall intensity at the exact duration and ARI prescribed by the
original method plus its MAR/reference period or other rainfall variables.
Do not infer missing calibration values from source names. Goldfields method
selection and equation-specific fields are owned by Issue #8; the Pilbara
PR #5 is untouched.

### Data acquisition/rights

- Official [Data Hub API / attribution](https://data.arr-software.org/about)
  documents GET point queries and POST boundary queries, exact request switches
  (not guaranteed JSON layer keys), exports and CC BY 4.0 attribution. `All=1`
  omits All IFD Datasets, climate-adjusted IFD datasets and baseflow. Use specific
  requested layers; inspect actual response version/keys. Point acceptance is
  not polygon result acceptance. Retain response warnings and companion HTML/PDF
  because JSON may omit source unit, baseline, sampled datum or grid position.
- BoM extent downloads are limited to 10,000 cells per request and provided
  for project-specific use. Official FAQ cautions against local databases
  being used as current indefinitely; record date and check at start of a
  project/design cycle. #370 owns WA-wide acquisition, consent, coverage and
  tile/region checks. No request splitting to bypass terms, unattended retries,
  anti-bot bypass or bulk request. No live data calls in this adapter/tests.
- Source data © Commonwealth of Australia 2016, Bureau of Meteorology
  (BoM design rainfall), and © Commonwealth of Australia (Geoscience
  Australia) (ARR data), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
  as stated by Data Hub. Preserve [BoM conditions](https://www.bom.gov.au/copyright)
  and [disclaimer](https://www.bom.gov.au/disclaimer), [ARR terms](https://arr.ga.gov.au/terms-and-conditions)
  and third-party notices; verify rights for each additional source. No endorsement.
  Ryan Tools uses Sustainable Use License; call the existing API in an approved
  environment, do not vendor its code or test-data archive. Independent implementation
  here uses only standard library; no new dependency or licence selection.

## Usage / integration

1. Use Issue #7's catchment characterisation, or an approved surveyed location,
   then identify source/region per method with strict CRS and scope declaration.
2. Prefer offline raw source files from a qualified local dataset/export/cache.
   Ryan `PointCache.get(point, source)` returns original checked bytes (or
   missing), not retrieval timestamp. Preserve matching source capture receipt,
   provider metadata and actual UTC time where available from acquisition record;
   don't use current filesystem mtime as acquisition date. No reader for WA mosaic
   prior to the confirmed #370 format. For approved public acquisition only,
   reuse upstream `generate_spatial_ifd.py` / `collect_grids` (default
   `max_new_points=0`) or PyTUFLOW's explicit fetch in the existing workflow
   after provider consent; not this tool. No automatic fallback.
3. Construct `Location(latitude, longitude, crs, role, geometry_sha256)`:
   signed decimal degrees, explicit datum; catchment requires fingerprint of
   exact geometry bytes, verified independently by caller. Record CRS transformations,
   sampling policy, actual centroid/representative/outlet and region warnings
   in receipt assumptions. Group receipts by actual location/role; different
   layer locations are not silently considered equivalent.
4. Construct `Receipt` with dataset, exact source key, data/provider versions
   (not a local cache name), source URL, licence, location, retrieved and received
   dates, raw SHA-256, reader/version, assumptions, native units and
   `location_verified`. Verify fields against provider metadata and independently
   compare coordinates; unknown sampling/datum -> false, restrict to reference.
   Keep acquisition time and headers separately where possible. Required version
   and maximum age are caller policy; 30 days in replay is illustrative,
   not an ARR rule. Stale or unknown retrieval cannot pass normal use even with
   matching bytes; explicit reference-only runs have a non-production status.
5. Use `read_arr_bom_point` for verified shape of ARR 2026v1 native point response;
   the direct adapter delegates exact table, coordinate and dimension checks to
   Ryan #351. It refuses alternative versions/keys and does not retrieve data.
   Only defined point/centroid roles, GDA94 or WGS84 conventions, explicit
   native units and baseline. JSON itself lacks datum; don't set location_verified
   without reviewed evidence. For BoM CSV or catchment-mean depth use approved
   upstream readers and pass declared records through `normalize_ifd`.
   The generic interface cannot prove caller's parsed values came from raw bytes;
   caller must compare against source and retain reader/version/evidence.
6. `IFDContext` holds source/version, source unit, climate basis, adjustment
   state, spatial basis and location. Actual and required contexts must match
   exactly. `Event(duration_min, frequency, frequency_kind)` uses explicit
   AEP percent, legacy ARI years or EY. `IFDRow` preserves original number/unit.
   Calculation only: D_mm = I_mm/h × (duration_min/60);
   I_mm/h = D_mm × (60/duration_min). No interpolation, nearest event, guessed
   units or transformations. Source table with duplicate values for one event,
   missing event/duration, nonpositive or nonfinite rainfall fails.
7. Before any upstream climate/ARF calculation, call
   `check_adjustments(context, apply_climate=..., apply_arf=...)`; this rejects
   repeat corrections and all legacy changes. It does not endorse ARF on
   spatially averaged point depths or climate applicability; engineer must
   review chosen algorithm. Regenerate receipt/context for the *new* output
   with its correct joint source and climate/ARF state; retain parents.
8. `verify_receipts` accepts a list of (Receipt, raw Path) for a single location
   and exact required dataset mapping to (source_key, data_version,
   provider_version, units). It checks receipt availability, freshness,
   hashes, units/versions and duplicates (select one deliberate snapshot,
   never merge retries). Composite native unit field may be e.g. `IL:mm;CL:mm/h`.
   This is a metadata/raw integrity gate only: existing PyTUFLOW/BoM/other
   readers must validate actual ancillary values, completeness, range,
   patterns and event selection before use. Do not interpret its result as
   data acceptance. Retain all raw files and their receipts locally; for a
   multi-file dataset use distinct named receipts per member.
9. `IFDResult.write_manifest(path)` creates a new deterministic JSON only;
   returns manifest SHA-256; original files untouched. Store output hash beside
   run evidence. Rows retain original value/unit and normalized depth/intensity;
   raw SHA and actual location, versions, date, assumptions, exact events and
   review status follow each group. No local paths serialized. Output is not
   anonymised; never commit a private manifest. Later methods consume exact
   required records only after reviewing QA and adoption. See reference example
   under [fixtures](../../tests/fixtures/rainfall-inputs/README.md).

```python
from datetime import date
from pathlib import Path
from improvement_opportunities.rainfall_inputs import (
    Event,
    IFDContext,
    IFDRow,
    Location,
    Receipt,
    normalize_ifd,
)

# Illustrative only; adapt approved upstream output, not inferred rainfall.
loc = Location(-30.0, 120.0, "EPSG:4283", "point")
ctx = IFDContext("BoM2016", "BoM/native", "2016", "approved-export", "mm", "1961-1990", False, "point", loc)


# receipt: construct from actual source bytes and capture metadata, verified
# against ctx; raw_path: existing path. Do not invent the missing metadata.
def qualify(rows: list[IFDRow], receipt: Receipt, raw_path: Path):
    return normalize_ifd(
        rows,
        receipt,
        raw_path,
        actual=ctx,
        required=ctx,
        events=(Event(60, 1, "AEP_percent"),),
        as_of=date(2026, 12, 3),
        max_age_days=30,
    )
```

See [work record](../work/issue-9-rainfall-input-qualification.md) for verification,
scope and outstanding provider gates.

## Ancillary point-layer qualification (follow-up)

The optional `rainfall_inputs.ancillary` module adds a **read-only** bridge to
the actual PyTUFLOW `ArrApiResponse.layer` reader, not a second ARR parser or
rainfall-processing implementation. Install an approved ARR-capable PyTUFLOW
version separately; the core package still has no runtime dependencies.
No other reader is automatically substituted when it is unavailable.

```python
from datetime import date
from pathlib import Path

from improvement_opportunities.rainfall_inputs import Event, Location, Receipt
from improvement_opportunities.rainfall_inputs.ancillary import exact_event_cell, read_arr_point_layers


def inspect_burst_loss(
    raw: Path,
    receipt: Receipt,
    site: Location,
    as_of: date,
    max_age_days: int,
) -> object:
    # Example for an explicitly selected ARR 2026v1 NSW layer ONLY.
    # Confirm the actual provider metadata, units and method before selecting.
    layers = read_arr_point_layers(
        raw,
        [receipt],
        {"burst": ("BurstLossesNew", "2026_v1", "2026v1", "mm or Use PB TP")},
        location=site,
        as_of=as_of,
        max_age_days=max_age_days,
    )
    return exact_event_cell(layers["burst"], Event(60, 1, "AEP_percent"))
```

Use a receipt per exact requested layer, all for the **same raw response and
provider version**. The bridge checks the receipts, raw SHA, root version,
numeric latitude/longitude echo, explicit centroid-sampling flag, and presence
of nonempty named layers; it does not establish a datum from coordinate
equality. Only point/centroid scalar requests are accepted (no geometry
fingerprint or catchment-mean input). Layer-level versions and units must be
attested from source metadata by the caller. The literal provider version
`unversioned` requires explicit `reference_only=True`, never ordinary use.
Keep raw files, receipts, exact layer names and review status together; do not
assemble a synthetic response from separate captures. Receipt-only checks
remain appropriate for CSV/ZIP and other local products.

`exact_event_cell` checks a saved ARR split table's duration axis (integer
minutes), numeric AEP percent axis, shape, duplicate labels, and exact requested
event. Returns the **original** value, not normalized IL, a rainfall factor or
an adopted parameter; blanks/nonfinite numeric values fail, and explicit
"Use PB TP" markers are retained. It is a QA helper for source-specific split
tables, **not** an interpolation function or a general-purpose parser.
Nested pattern cells, source-specific units, physical ranges, percentile,
climate baseline and marker resolution must still be validated by the relevant
maintained consumer. Do not interpret a marker as a numeric loss, apply
preburst to an already derived burst loss, or infer WA losses from NSW values.

### Reference evidence and remaining gates

The [ancillary replay](../../tests/fixtures/rainfall-inputs/README.md#ancillary-replay)
uses retained public/authorised source fixtures and the actual pinned PyTUFLOW
1.3.1 reader. It compares a current NSW versioned response against the official
Data Hub display, plus separate historical/unversioned cached reader fixtures
against the official display and ARR Book 2 v4.2 Table 2.4.2. It checks
preburst and burst-loss exact cells at six AEPs, one recommended preburst
pattern and derived depth, nine ARF coefficients, six storm-loss rows, and the
selection and increments of 20 design temporal patterns. The superseded NSW
loss pair is not substituted for the current table. NSW guidance confirms,
for the example's Northern Rivers region at 10% AEP, storm IL 20 mm and CL
2 mm/h; do not apply that jurisdiction-specific result in WA.
Climate accessor outputs also match selected displayed factors, but the
cached climate fixture lacks a location, version and acquisition date:
diagnostic only, not a qualified project climate dataset.

These checks establish bounded prospective reuse, **not** all-product live
acquisition acceptance. A valid project package still requires location,
dataset version and coverage evidence for each product, the approved WA
regional inputs, exactly selected IFD and CC baseline, ARF applicability,
TP ensemble/area and loss adoption decisions. Confirmation of #369 and delivery
from #370, MAR period/aggregation, ARR1987 archive inputs and independent WA
holdouts remain outstanding. No new data requests, statewide acquisition,
calibration, PMP methodology or engineering promotion in this follow-up.

## Historical rainfall and mean annual rainfall (follow-up)

This checkpoint adds `rainfall_inputs.climatology` and
`rainfall_inputs.legacy_arr87`. These are offline **input candidates** with
receipt checks, not regional-method or engineering adoption. The approved
source and required period must be chosen independently before extraction.

### Mean annual rainfall paths

| Source | Acquisition and meaning | Qualification limits |
| --- | --- | --- |
| BoM [Climate Data Online](https://www.bom.gov.au/climate/data/), [station statistics](https://www.bom.gov.au/climate/cdo/about/about-stats.shtml), [rainfall definitions](https://www.bom.gov.au/climate/cdo/about/definitionsrain.shtml) | Public station ID, annual mean in mm and record statistics; obtain CSV through the station page where available. Source facts are tied to a station, record span and statistic. | The Years field is available-month equivalents divided by 12, not necessarily complete calendar years. Use the source Annual **mean**, not median, a sum of rounded monthly displays, an annual total for one year, or a station value as catchment mean. Record station moves/data quality, period and representativeness. BoM cautions about records shorter than 30 years. |
| BoM [AGCD 1991–2020](https://www.bom.gov.au/climate/maps/averages/rainfall/about.shtml), [metadata](https://www.bom.gov.au/climate/maps/averages/rainfall/metadata.shtml) | Annual mean grid, NetCDF/Arc-ASCII; 0.05° nominal grid or 0.01° on request. | Metadata imposes separate data supply/reproduction restrictions. Obtain approved source files and rights, no public data redistribution. Metadata describes 1991–2020; older [climatology products](https://www.bom.gov.au/climate/averages/climatology/gridded-data-info/gridded_datasets_summary.shtml) list 1981–2010 and [legacy catalogue](https://www.bom.gov.au/climate/averages/climatology/gridded-data-info/gridded-info.shtml) 1961–1990; do not silently interchange periods or assume source precision. |
| Queensland Government [SILO](https://www.longpaddock.qld.gov.au/silo/gridded-data/) | National monthly rainfall (monthly total mm), 1889 onwards; whole-year NetCDFs via publicly documented `Official/annual/monthly_rain/<year>.monthly_rain.nc` S3 path. Can acquire once nationally without sending project coordinates, subject to local rights/policy. | Distinct interpolated climate product, not native AGCD or legacy ARR calibration. Need a reviewed temporal aggregation, complete Jan–Dec totals for every included year, NoData and exact spatial grid/coverage checks. The published [illustrative Python example](https://www.longpaddock.qld.gov.au/silo/gridded-data/python/) averages monthly values and uses an exclusive upper year bound; do not use that as computing a complete annual total or inclusive period. No SILO downloader/NetCDF parser here. |
| Historical method-specific MAR | Establish period, source geography and sampling from original regional method/calibration documentation. | Issue #8 and engineering review must determine the applicable historical parameter. No replacement by contemporary climatology, station proxy, RFFE or a generic map. |

Interface:

- Construct `MARContext(source_key, data_version, provider_version, source_unit,
  first_year, last_year, period_kind, spatial_basis, location, station_id=None,
  geometry_layer=None)`; set `required` from the approved method and
  `actual` from source metadata. Exact equality required. The annual-mean
  quantity in source mm or mm/year is expressed as mm/year in the result
  (annual average of annual totals, not arbitrary temporal depths).
  Fixed complete calendar periods cannot end in the current year.
- `qualify_point_mar(value, receipt, raw_path, actual=..., required=...,
  as_of=..., max_age_days=..., station_years_equivalent=...)` accepts a
  verified declared station or grid-centre mean, verifies source receipt,
  units, version, period, location and hash, and warns of station records
  shorter than 30 years. The source value and metadata are read/verified
  by the caller; no unverified CSV schema is assumed. The public
  Leonora station example is a reference only, not a project input.
- For a catchment, from approved original grid select a **native-cell** subset
  covering the full delineated upstream catchment; no regridding, smoothing,
  interpolation or mask based on centroid. Use established GDAL/QGIS
  conversion/cropping or upstream source reader. Retain the original source
  file, original SHA, source variable, year window, nodata/resolution/CRS,
  units/scale/offset, exact extraction commands/settings, and derived subset
  SHA in the project evidence and receipt assumptions. A local annual-mean
  raster must be unpacked (scale 1, offset 0) with embedded CRS, one band,
  positive valid pixels, square unrotated geographic GDA94/WGS84 grid,
  no sidecars and no more than 10,000 cells (Ryan #351 bound).
  Zero grid pixels are deliberately unsupported by the reused positive-depth
  raster validator; do not coerce them. Point MAR can be nonnegative.
- Prepare a closed self-contained GeoPackage with the precise delineated
  catchment as the named layer in `MARContext.geometry_layer`, already in
  the raster's geographic CRS; hash it in `Location.geometry_sha256`. Preserve
  transformation and upstream delineation evidence. Call:
  `read_mar_catchment(tif, gpkg, receipt, actual=..., required=...,
  as_of=..., max_age_days=...)`. It reuses Ryan's
  `read_reference_raster`, `read_catchment_polygon` and `catchment_weights`,
  and NumPy weighted mean over physical ellipsoidal cell-intersection areas.
  No IFD event or ARF applied. Reject uncovered extent, any intersected NoData,
  inconsistent embedded unit, scale/offset, external dependencies or CRS.
  NoData outside the polygon is allowed. Review actual vs covered area and
  layer identity; the upstream area closure tolerance is 1e-6 relative.
- Receipt dataset is `MAR`, with exact source identifiers, native annual
  mean unit, location, source/extraction dates and hash of consumed bytes.
  An unversioned source requires reference-only; source-neutral values need
  operator verification rather than fabricated product releases. If raw
  input download date is unknown, use reference-only even with a known
  observation period. Retain the result context and receipt; do not regard
  an old climatology period as "stale" merely because the period ended long
  ago: freshness checks address acquisition age, method period is independent.

### Historical ARR1987 source paths

BoM's [legacy tool](https://www.bom.gov.au/cgi-bin/hydro/has/CDIRSWebBasic)
was reachable as a non-Flash form on review date. It has an explicit terms
and coordinate acknowledgement. Its original response schema, datum and
automated access remain unqualified; no form submission was made. For an
authorised location, locally retain the saved chart/table and displayed
grid point, request point/datum, raw data and polynomial table where
available. If no permitted archive is obtained, flag missing; do not
convert a current BoM/ARR AEP into an ARR87 input.

| Historical parameter | Interface |
| --- | --- |
| Raw six master values (ARR1987 Vol. 2) | At 2- and 50-year **ARI** for 1, 12 and 72 hours, original intensities mm/h. Source: [BoM FAQ](https://www.bom.gov.au/water/designRainfalls/ifd/ifd-faq.shtml), [BoM Perth comparison](https://www.bom.gov.au/water/designRainfalls/document/Perth_2016IFDs.pdf). Do not obtain these from fitted polynomial or switch to current IFD. |
| Regional coefficient of skewness; F2/F50 geographical short-duration factors | Original source values including sign of skew, finite and positive factors; terminology also shown in publicly documented [Maroubra flood study Table 7](https://www.randwick.nsw.gov.au/__data/assets/pdf_file/0014/200453/2.-Maroubra-Bay-Flood-Study.pdf#page=23). Region and full underlying equation not adopted. |
| Tabulated ARR87 intensity | Existing `normalize_ifd` context ARR1987, historical point, mm/h and native ARI years (13 standard durations). |
| Saved coefficient table | `ARR87Curve(ari_year, coefficients)`, seven constants A through G in that order. Evaluate only selected standard ARIs 1/2/5/10/20/50/100, 5–4320 integer minutes. BoM's [published help](https://www.bom.gov.au/water/designRainfalls/ifd-arr87/howtoIFDTool.shtml) specifies ln(I) as a sixth-degree polynomial of ln(T), T in hours; evaluate by Horner then exponentiate. No extrapolation or interpolation across ARIs. Comparison against table must account for published three-significant-figure rounding; preserve unrounded coefficient result. |

Use `qualify_arr87_curves(curves, receipt, raw_path, requested=...,
events=..., required_provider_version=..., as_of=..., max_age_days=...)`
to retain original coefficients, sampled node, requested point and exact
normalized intensity/depth rows. Receipt dataset `ARR1987_polynomial`,
source key `BoM ARR87 coefficients`, data version `ARR1987`, units
`ln(mm/h) coefficients A-G; ln(hours)`. Validate original table and
coefficient order separately; raw hash does not authenticate transcribed
values. For a raw master set use `ARR87MasterInputs(intensities, skew, f2, f50)`
and `qualify_arr87_master_inputs` instead. Receipt dataset
`ARR1987_master_inputs`, source key `BoM ARR87 raw data`, data version
`ARR1987`, units `mm/h; skew,F2,F50 dimensionless`. All six exact events
required. The source is the raw chart inputs, not fitted curve output or
modern ARI/AEP approximations. Both interfaces require the receipt location
to be the sampled node, and the requested location in the same confirmed
datum, on/within strictly half the 0.025° grid cell in each axis. Ties and
unknown datum fail normal qualification; use reference-only where unresolved.

These result dataclasses carry receipt, original inputs, context/location,
review date, freshness policy and `status` (plus MAR `warnings`).
For a project-local JSON evidence file serialize `dataclasses.asdict(result)`
with the result's explicit status/warnings and date ISO strings, sorted keys,
`allow_nan=False`, exclusive creation, and SHA-256 of written bytes; no local
paths or private manifest in public Git. Preserve raw files separately.
Interpretation of source/version and adoption remain distinct from QA.
Do not add climate uplift, ARF, or produce regional-method discharges from
these historical input helpers.

[Legacy/MAR replay](../../tests/fixtures/rainfall-inputs/README.md#legacy-and-mar-replay)
demonstrates the published Bathurst coefficient example, the BoM public
station statistic and actual pinned Ryan raster/catchment APIs on a synthetic
fractionally covered grid. Real WA climatology and archival captures need
authorisation, retention and comparison with the source. Neither is deemed
acquired or engineering-qualified by this checkpoint.

## Native BoM2016 point CSV handoff (follow-up)

Use `rainfall_inputs.bom_point.read_bom_point_csv` on an **already retained,
authorised, unadjusted annual** BoM IFD or All Design CSV. It delegates
parsing to the existing public `pyrorb.bom_ifd.parse_bom_ifd_csv` API; it does
not acquire files, implement a second CSV grammar, or calculate modern IFD
curves. [Ryan's original Margaret River CSV replay](https://github.com/Chain-Frost/ryan-tools/blob/main/docs/work/2026-11-28-nested-frequency-storms.md#29-november-2026--original-bom-export-acceptance-and-main-reconciliation)
already verified the reader on original IFD and all-design source files.
Do not redistribute those privately retained sources. PyRORB uses the
Sustainable Use License; use an approved installation, not vendored code.
Local point playback was tested against
[reader source a7fccac](https://github.com/Chain-Frost/pyrorb/blob/a7fccacf1b964a598680803f47dcac208789b1bf/src/pyrorb/bom_ifd.py).
The portable package does not require PyRORB; unavailable reader fails
explicitly. The supported reader grammar is IFD/All Design depth/intensity,
UTF-8 with optional BOM, not standalone very-frequent/rare CSV, modified
seasonal tables, ARR JSON, legacy ARR87 CSV or gridded rasters.

For integration, construct a new context/receipt from the approved source:

- `product="BoM2016"`, `source_key="BoM2016/CSV/ifd"` or
  `"BoM2016/CSV/all_design"`, `data_version="2016"`,
  `provider_version="BoM Design Rainfall System (2016 methodology)"`.
  The latter identifies the source system, not a new revision just because
  a subsequent issue date appears. Record any additional publisher
  revision metadata separately.
- Native rainfall unit `"mm"` or `"mm/h"`, nominal climate basis
  `"1961-1990"`, no climate/ARF/winter factor applied, spatial basis
  `"point"`. Independently confirm these against source metadata; the CSV
  alone cannot prove absence of a manual alteration or datum.
- `required.location` and `receipt.location` are the **displayed nearest
  grid-cell centre**, not the requested location. Provide the separately
  recorded request echo as `requested` (exact printed decimal values,
  explicit matching geographic datum; no catchment geometry). Retain the
  original GIS coordinate, transformation, rounding and role separately.
  Both printed coordinate pairs are checked against the parsed CSV;
  the centre must be on the half-offset 0.025° grid and at most 0.0125° away
  in each coordinate. Exact half-cell ties use the independently verified
  publisher echo, not a chosen rounding rule. If datum or source identity
  remains uncertain, use `reference_only=True`, `location_verified=False`.
- `issued_on` is the independently checked calendar date printed in the
  CSV (English month name); `receipt.retrieved_on` is when original bytes
  were actually acquired. They are not interchangeable. Keep the source
  issue date, raw bytes/hash, receipt date, source rights, reader version,
  and freshness policy. Repeated metadata records are rejected.
- Event semantics: literal percent -> `AEP_percent`, literal EY -> `EY`,
  one-in-N AEP -> exactly 100/N percent if the event interface can represent
  it exactly (e.g. 1 in 200 -> 0.5%); duplicate probabilities after
  this conversion fail. Never infer a legacy ARI or map 0.5 EY to
  50% AEP, 0.2 EY to 20% AEP, or 1 EY to rounded 63.2% AEP. No interpolation
  or silent missing-event substitution. The requested row order is preserved.

```python
from improvement_opportunities.rainfall_inputs.bom_point import read_bom_point_csv

# All variables below come from the approved local capture and reviewed policy.
result = read_bom_point_csv(
    raw_csv,
    receipt,
    context,
    events,
    requested=request_echo,
    issued_on=printed_date,
    as_of=review_date,
    max_age_days=approved_max_age,
)
rows = result.normalized.rows  # exact point IFD, not areal/design approval
manifest_sha256 = result.write_manifest(new_evidence_path)
```

Use the wrapper's manifest (not just the nested normalized result) so the
request echo, issue date and exact original labels are retained alongside
the sampled grid cell, source SHA-256, metadata, native and normalized units,
and reference/engineering-review status. Keep the original CSV separately;
the manifest must remain private for confidential projects.

Independent, **reference-only** WA evidence: two published Perth 2016 grid
cells and a separate EY display, transcribed from three indexed BoM pages
with differing issue dates. [Fixture replay](../../tests/fixtures/rainfall-inputs/README.md#perth-point-display-replay)
checks 33 paired values using actual PyRORB on generated CSVs, not native
exports, plus eight independent published polynomial checks. No claim of
BoM/ARR equivalence, datum qualification, native WA mosaic coverage, horizon
or regional classification. Only the published ordinary annual tables are
used, not the separately displayed winter factors. No new provider request,
private file or query is required. Ryan #369/#370 remain the gates for
authorised original WA grids and a qualified local provider.

## Native BoM2016 catchment-mean point depths (offline grid handoff)

Use `rainfall_inputs.bom_grid.read_bom_catchment_grids` only for an already
authorised and retained **single bounded extent** of original BoM2016 ASCII
event grids. This closes the handoff from an existing capture to a
catchment-specific table: no acquisition, cache population, mosaic, tile
selection, grid interpolation, reprojection or new numerical algorithm.
Existing Ryan Tools #351 raster reader, polygon loader, ellipsoidal
intersection weights and weighted depth are the actual consumers. Use an
approved installation (Sustainable Use License); not a vendored copy.

Contract:

- Select the exact original unadjusted annual depth members using the
  [BoM source naming convention](https://www.bom.gov.au/water/designRainfalls/revised-ifd/?content=help):
  `catchment_depth_<minutes>min_<AEP code>aep.txt.asc`. Supported are the
  29 standard minutes and ten explicit annual AEP percentages
  50, 20, 10, 5, 2, 1, 0.5, 0.2, 0.1, 0.05. The native codes are the
  exact percentage times 1000 with leading zeros. The very frequent/EY
  and historical ARI label families are deliberately excluded; e.g.
  the 39347 code is not admitted as 39.35% AEP or 2-year ARR1987 rainfall.
  No duration/event substitution. Retain original archives/member inventory,
  metadata and acquisition date; filenames alone cannot authenticate content.
- The original common GDA94 projection member must match SHA-256
  `2a908cb3e9616f9597a64dfb1b9726ed597b3c33eee8e1e7b633a8088c3d3202`
  from the accepted source fixture. Alternative projections or a changed
  definition require separate qualification rather than relabelling.
  Grids must be native AAIGrid, one band, 0.025° half-offset centres,
  GDA94, -9999 NoData, no packing or inconsistent units and exact common
  registration. All raw members independently hash-checked.
- Provide one closed GeoPackage with one full upstream polygon feature
  (possibly multipart) in the named GDA94 layer. The original public
  Esri JSON example is permitted only in reference mode. Record the
  exact geometry file hash, layer and provenance (including Issue #7
  reviewed output identity, transformation and derivation of original
  geometry where applicable). Do not use a clipped flood-model footprint,
  union of unrelated subcatchments, arbitrary bound or a point as area.
  Catchment location coordinates are a declared anchor only; polygon
  intersections determine sampling. Inputs must be self-contained,
  no sidecars or pending transactions.
- For each requested event provide `NativeGridSource(event, path, receipt)`.
  Each receipt has dataset `IFD`, source key
  `BoM2016/ASCII/point-depth`, data version `2016`, provider version
  `BoM Design Rainfall System (2016 methodology)`, units `mm` and the
  same exact catchment location/hash. Select one reviewed acquisition
  set with a nonempty `capture_id`; all source receipt and retrieval
  dates must match. Equal dates and operator-assigned identifier alone
  cannot prove a common capture set. Unknown acquisition dates mean
  reference-only, not a refreshed source. Source and geometry hashes
  are rechecked after the read.
- Context must be BoM2016, nominal 1961–1990, not climate-adjusted,
  spatial basis `catchment_mean_point_depth`. No ARF is applied.
  Ryan weights require complete catchment coverage and area closure;
  any contributing NoData fails, not a mean over the remaining footprint.
  Zero-weight NoData outside the catchment is ignored. The event mean
  is the area-weighted average of **point** depths, not true areal IFD.
  Review the correct method of ARF and climate application separately;
  do not infer that this is a catchment design-storm rainfall or that
  downstream ARF is necessarily applicable.

```python
from improvement_opportunities.rainfall_inputs.bom_grid import read_bom_catchment_grids

# Construct these objects from existing approved, locally retained files.
result = read_bom_catchment_grids(
    sources,
    context,
    events,
    capture_id=reviewed_capture_id,
    projection_path=original_projection,
    geometry_path=reviewed_polygon,
    geometry_layer=layer_name,
    geometry_provenance=reviewed_geometry_record,
    as_of=review_date,
    max_age_days=approved_max_age,
)
rows = result.rows
manifest_hash = result.write_manifest(new_evidence_path)
```

The new exclusive-create manifest records the exact grid registration,
original projection hash, geometry layer/hash/provenance, full and covered
area, number of contributing cells, each original filename and receipt,
depth and intensity, status, dates and policy. No raw catchment file or
coordinates are sent anywhere. Private manifests are not anonymised;
keep them local and do not commit them.

The [native catchment replay](../../tests/fixtures/rainfall-inputs/README.md#native-catchment-grid-replay)
demonstrates actual retained original NSW files and public Geofabric
geometry, plus synthetic fractional-cell and invalid-source tests. It is
not new provider acceptance or a real WA catchment. Ryan #370 has validated
WA boundary and tile planning but received HTTP 403 before a BoM extent
submission; no WA rainfall grids acquired. Do not retry or bypass. Future
#370 delivery format/region data and original WA holdout remain a separate
qualification gate. Do not add a mosaic reader or classify ARR regions
using the ABS state boundary.


## 9 December 2026 — Datapack distribution and project intake (supersedes acquisition status above)

The repository formerly named `Chain-Frost/pmp-datapack` now resolves to
[Hydrology Datapack](https://github.com/Chain-Frost/hydrology-datapack),
same GitHub ID 1475251203. Ryan Tools [#370](https://github.com/Chain-Frost/ryan-tools/pull/370)
merged 5 December: Datapack owns acquisition, preparation, admission and
distribution; Ryan Tools owns consumers and [#369](https://github.com/Chain-Frost/ryan-tools/issues/369)
provider datum/rounding/access. Datapack [#17](https://github.com/Chain-Frost/hydrology-datapack/issues/17)
and [#21](https://github.com/Chain-Frost/hydrology-datapack/issues/21) are closed;
the latter's [publication receipt](https://github.com/Chain-Frost/hydrology-datapack/issues/21#issuecomment-7502555727)
transfers remaining consumer work to [Ryan Tools #394](https://github.com/Chain-Frost/ryan-tools/issues/394).
The earlier HTTP 403 and zero WA-wide grids statements are historical, not
the current acquisition status.

### Data availability and ownership register

Statuses separate publication, local preparation, reader capability and
engineering adoption. No actual release payload opened in this checkpoint.
Use current [v1.2 release](https://github.com/Chain-Frost/hydrology-datapack/releases/tag/v1.2.0)
and its exact [inventory](https://github.com/Chain-Frost/hydrology-datapack/releases/download/v1.2.0/datapack-v1.2.json),
not historical retired release links or automatically selected latest data.

| Input | Availability / qualification as of 9 December | Maintained owner and project-specific route / remaining gate |
| --- | --- | --- |
| BoM 2016 WA IFD | Published in v1.2.0 complete profile; owner-approved prepared payload; 522 bands, native EPSG:4283 0.025 degrees. Resource `bom.ifd.wa.2016.depths`, schema `bom.ifd.wa.2016.netcdf-v1`, SHA-256 `aaf1c6eed0eef19fb1117948a8900b0331e8712ba8678e22543fa1dc98fe9f6a`. Transport verified upstream, science/project readback not established here. | Datapack #23 / Toolkit #84 transport; Ryan #394 owns native decoding, exact event selection, weighting and 15-catchment validation. No NetCDF reader in this PR. Existing #13 point CSV/ARR native JSON and original ASCII intake remain bounded alternatives. |
| Contemporary ARR recommended IFD | Saved point responses supported by upstream reader; native WA pack is not ARR recommended/2030/CC-adjusted rainfall. | PyTUFLOW / Ryan #393, #369; explicitly select product, source date/version and baseline. No automatic substitution or acquisition. |
| MAR | No verified maintained MAR pack identified; BoM station/AGCD and prospective SILO route in existing catalogue. | Datapack admission if proposed; #13 existing station/annual-mean local raster handoff. Method-specific historical catchment mean and averaging period remain unresolved. |
| ARR1987 IFD | No maintained archive pack identified; existing saved coefficient/master-chart interfaces. | #9/#13 consumer; #22 method applicability. Prefer authorised archive coefficients, original chart or reviewed retained calculations. No modern IFD or PMP substitute. |
| Initial/continuing losses | Saved ARR point layers; loss-rate guideline table independently admitted and prepared in Datapack #18 (seven groups, 42 coefficients); not site-specific IL/CL. Exact inclusion in v1.2 not verified from inventory here. | Ryan #317/#319/#322/#323/#324 and PyTUFLOW; need correct jurisdiction, storm/burst/preburst convention, versioned region and adopted IL/CL. |
| Temporal patterns | Datapack #19 merged preparation and v2 transport; 32 original archives, four authorised-local Parquet payloads; public inclusion in v1.2 not verified. PyRORB #409 merged prepared reader; Ryan #390 candidate for BoM screening. | Use exact prepared-reference JSON and component IDs, `parse_prepared_pattern_reference`; don't duplicate Parquet decoding. Compatible released dependencies and real donor selection/parity evidence still to reconcile. No prepared ARR2026 ArrEngine injection established. |
| Preburst | Existing saved point layer exact lookup and PyTUFLOW accessors qualified on bounded NSW reference. | Need actual versioned WA source and exact percentile, event, basis and pattern. No double subtraction. |
| ARF | Existing ARR ARFParams + PyTUFLOW/ Ryan ARF workflow; #13 reference coefficients checked. No confirmed authoritative offline region profile from release inventory. | Preserve exact coefficient group and event/area applicability; no repeat adjustment or new equation. |
| Climate | Previously admitted `arr.climate.rainfall-rates` and `arr.climate.global-warming`; #18 prepared/admitted loss-rate reference. v1.2 notes include ARR climate references; exact inventory/versions not read here. | Reuse maintained tables and existing climate API; guideline rates and scenario warming are not location-specific provider factors. Record baseline, horizon, SSP/GWL, duration and IL/CL state. |
| Regional classifications | Datapack #17 reports 55 candidate polygons prepared locally. ABS state boundary is not an ARR loss/TP/ARF or ARR87 region. No authoritative provider-to-polygon selection/coverage confirmation here. | Datapack admission and #369; explicit source-specific classification evidence, boundary uncertainty and reviewed full catchment. Do not infer legacy zones from modern regions. |

Datapack v1.2 release ID 473119258, asset bundle 398,369,252 bytes, SHA-256
`b2ae9d088bf168d9cc2cbffc943a47d605740def551bd762689dd1f2619ae4ea`.
Inventory asset SHA-256
`a91ebc13a48d82c54ee577a5f3a0df99045e3484119c79a0163fef157487dfb7`.
See [#23 consolidated release record](https://github.com/Chain-Frost/hydrology-datapack/blob/954d9d64f41c228d4415be10f28c36f1b1eeefd4/docs/CONSOLIDATED_RELEASE.md).
Use the existing official release downloader once in an authorised environment,
or reuse an already installed pack. For sealed installed data Toolkit
`RegistrySet.resolve`, `Registry.reference`, `Registry.file_resource` provide
resource identity and verified path; #84 adds NetCDF transport only, not
a scientific decoder. Direct inventory access returned 404 via connector
and local GitHub DNS was unavailable; do not assume individual dataset
paths, payload hashes beyond the known pins, or NetCDF dimension names.

### Project extraction / integration boundary

1. Bind catchment ID, full polygon hash, reviewed outlet/centroid and CRS
   to #14 output. Request exact method-specific event/frequency, location
   role, source version, units, climate basis and spatial basis.
2. Resolve an exact trusted release/profile/resource/schema and hash using
   the maintained registry; retain source/notice, retrieval/acquisition
   evidence and extraction receipt. Distinguish prepared release date from
   actual acquisition and local receipt dates.
3. For modern WA IFD use the forthcoming #394 reader and existing #351
   weighting, not the original ASCII adapter on renamed/reprojected grids.
   Qualify source-token identities, valid-mask, full coverage and exact
   events against original native references; preserve depth precision.
   Handoff normalized rows through existing `normalize_ifd` only after
   extraction provenance is verified. For large payloads agree the
   maintained reader's streaming/hash receipt contract before wiring:
   existing `Receipt.verify` reads whole files. No speculative wrapper
   or memory-heavy repeated NetCDF reads.
4. Current ARR/BoM and ancillary paths remain distinct. Use existing
   receipt/normalization and `check_adjustments`; rebind context and
   provenance on adjusted output. Never apply ARF or CC twice.
5. For each regional method distinguish unavailable, reference-only,
   input-checks-passed and engineering-accepted. Keep unavailable values
   null/blocked. #22 historical PRM requires original point rainfall
   intensity at exact calculated duration; IFM does not require IFD,
   but selected branches require historical catchment MAR. Keep #20
   reporting schema unchanged pending agreed integration.

### Exact continuous ARR1987 duration handoff (#22)

BoM's [legacy technical help](https://www.bom.gov.au/water/designRainfalls/ifd-arr87/howtoIFDTool.shtml)
gives the saved sixth-degree log-intensity polynomial in log(hours), valid
from 5 min to 72 h at original standard ARIs. BoM's [FAQ](https://www.bom.gov.au/water/designRainfalls/ifd/ifd-faq.shtml)
explains why modern IFD cannot substitute for ARR87 PRM calibration.
The source PRM time of concentration is calculated in hours by the chosen
regional equation; do not round to integer minutes, select nearest modern
duration, interpolate across ARIs or recreate a curve from six raw masters.
The existing integer `Event` remains unchanged for table readers.
Use the historical-only interface:

```python
from improvement_opportunities.rainfall_inputs.legacy_arr87 import (
    ARR87ContinuousEvent,
    qualify_arr87_continuous_curves,
)

# reviewed_tc_hours is the exact method output; source ref identifies
# the equation, catchment inputs, review and unrounded tc calculation.
event = ARR87ContinuousEvent(reviewed_tc_hours, required_ari, tc_evidence)
result = qualify_arr87_continuous_curves(
    saved_curves,
    receipt,
    original_coefficients_path,
    requested=reviewed_point,
    events=(event,),
    required_provider_version=reviewed_provider_version,
    as_of=review_date,
    max_age_days=approved_max_age,
)
intensity_mm_per_hour = result.rows[0].intensity_mm_per_hour
manifest_sha256 = result.write_manifest(new_private_manifest_path)
```

Same historical receipt, exact nearest archived node/datum and raw hash
checks as the existing integer path, shared evaluator. Manifest records
original hours, equivalent non-rounded minutes, ARI, derivation reference,
original coefficients, depth/intensity, requested and sampled location,
source versions, units, status and false ARF/CC flags. Duplicate duration/ARI
pairs reject even with differing derivation notes. No numerical flow or
method acceptance. ARR87 curve data may have a wider ARI range than the
method: #22 must enforce its own supported events (currently 2–50 years)
and geographical/physical/sampling limits. A 100-year curve fixture tests
the historical reader, not a permitted regional flow estimate.

Historical acquisition: obtain an authorised original BoM ARR87 coefficient
export (or agency/library archive), including source edition, native node,
coordinate datum, original coefficients and original issue/acquisition
metadata. Independently verify against the original printed table or
authorised archive; an attested receipt does not prove transcribed values
came from those bytes. For raw master charts retain separate six intensities,
skew and F2/F50; don't reconstruct missing curves. If only historical
manually reviewed event intensity is available, retain exact tc/ARI,
original source and method review; don't claim curve qualification.
For #22 obtain Vol. 2 Fig. 5.8 or a defensibly equivalent reviewed historical
catchment MAR product and period; present-day station or raster climatology
is not a replacement. Historical input requests require permission; no
provider submission or confidential site used here.

## Integration handoff to Issue #24 / PR #29 (9 December 2026)

Use the reviewed catchment identity from #14 (full upstream polygon, not
an incremental subarea). The original #14 `catchments.gpkg/full_catchments`
can hold many catchments. **Do not pass that entire layer to an individual
rainfall request.** Existing Ryan `read_catchment_polygon` deliberately
unions all layer features. Native ASCII IFD already refuses multiple
features; MAR now also requires exactly one feature in its named GeoPackage
layer before opening the raster. For each eligible ID use maintained QGIS/GIS
export with an exact ID filter, preserving the full polygon (including
multipart features and holes); transform explicitly to the source grid CRS
with a reviewed datum operation, not CRS relabelling. Retain original #14
manifest/hash, source layer/ID, transformation, selected feature count,
closed per-ID GeoPackage SHA-256, layer name, and area/geometry reconciliation.
Use that extract's hash in `Location.geometry_sha256`; the full multi-site
file hash is not a per-catchment receipt. Do not enrich blocked or
unreviewed geometry records, even when rainfall is available.

| Consumer | Exact existing handoff | Integration decision |
| --- | --- | --- |
| #5 Pilbara Flavell 2000/2006 | Optional `mar_mm`, `rain_12h_50ari_mm`, `rain_24h_50ari_mm`, `rainfall_source` fields in reviewed catchment CSV; code treats these as supplementary sample-domain evidence, not regression inputs. | First offline Pilbara slice may run without them; preserve missing warnings. Populate only separately reviewed method-appropriate annual mean / original 50-year ARI depths at 720/1440 min, with receipt and manifest references. Native BoM AEP/EY is not original 50-year ARI; leave blank rather than silently map 2% AEP. Rainfall can affect sample-screening outcome even though it is not a regression driver. |
| #23 ARR1987 IFM | `Review.quantities["mar_mm"]` in mm/year, historical `mar_basis` and `mar_source`; screening only. | No design IFD required. No modern MAR replacement. Original historical map period and averaging basis remain unknown. |
| #23 ARR1987 PRM | Above historical MAR screening, original `ifd_basis`, `ifd_source`, `ifd_qualification`; separate `qualify_arr87_continuous_curves` result at exact tc in hours and ARI. | Keep historical point intensity, original probability basis and manifest; #23 remains METHOD_BLOCKED even when inputs pass. |
| #12 RFFE | Reviewed source interchange, not our rainfall inputs. | Do not supply inferred rainfall or modify RFFE result; its geometry/coordinates are a separate reviewed input. |
| #20 reporting / #29 orchestration | Existing #5 run/report schema; rainfall evidence is upstream input provenance. | Keep original artifacts/hashes and explicitly missing data. No invented new method IDs or climate/ARF flags in existing result schema. |

Native Datapack WA point/catchment extraction is still owned by
[Ryan Tools #394](https://github.com/Chain-Frost/ryan-tools/issues/394);
no reviewed API found. Until available, use only the existing reviewed
offline point/ASCII/annual-mean routes as applicable. The first Pilbara
regression milestone is not blocked by #394, but automatic WA extraction
and historical regional rainfall acceptance remain open. `reference_only`
or `input_checks_passed_not_engineering_approved` are not engineering
approval. All receipt dates, units, source version, exact event and
adjustment basis must be preserved; do not apply climate/ARF twice.
